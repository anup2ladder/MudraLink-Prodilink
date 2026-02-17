# Reverse Engineering Methodology

How the Mudra Link firmware command bytes were extracted. This documents the process for reproducibility and for extending the work to future SDK versions.

---

## Phase 1: Python SDK Source Analysis

**Source:** `pip install mudra-sdk` (version 0.2.0)

The Python SDK is pure Python wrapping `bleak` (BLE library) + a native shared library.

### Key files examined:
- `mudra_sdk/models/enums.py` — All BLE UUIDs, notification byte patterns, gesture types, command opcodes
- `mudra_sdk/service/ble_service.py` — BLE connection, notification handlers, command writing
- `mudra_sdk/models/computation_wrapper.py` — ctypes interface to native library
- `mudra_sdk/models/firmware_status.py` — Status byte index maps
- `mudra_sdk/libs/library_loader.py` — Platform detection (Windows/macOS only, NO Linux)

### What we learned:
- Complete BLE protocol (services, characteristics, notification formats)
- Command structure and parameter filling patterns
- License system architecture

### What was hidden:
- Firmware command byte arrays (`get_firmware_command_bytes()` calls native lib)
- Raw SNC/IMU data processing (`handle_data()` calls native lib)
- License validation logic

---

## Phase 2: Android SDK Decompilation

**Source:** `MudraAndroidSDK.aar` from github.com/wearable-devices/AndroidSDK
**Tool:** `jadx` (installed via `pacman -S jadx`)

```bash
jadx --deobf --show-bad-code -d decompiled MudraAndroidSDK.aar
```

### Key files examined:
- `mudraAndroidSDK/enums/FirmwareCommand.java` — Same pattern: `this.bytes = Mudra.getInstance().getFirmwareCommand(opcode)` → calls JNI native
- `mudraAndroidSDK/model/MudraDevice.java` — **Critical**: reveals how command bytes are used
  - `sendFirmwareHandType()`: uses only `bytes[0]` from template + parameter → confirms byte[0] is the command identifier
  - `setPointerSpeed()`: fills bytes[2] and bytes[4] → confirms 5-byte command layout
  - `setFirmwareTarget()`: fills bytes[1] and bytes[2] → confirms 3-byte template layout
- `mudraAndroidSDK/model/Mudra.java` — JNI native method declarations, `System.loadLibrary("MudraAndroid")`

### Key insight from Java source:
The Java code constructs new byte arrays using only `bytes[0]` from the template for simple commands. This confirmed that byte[0] is always the command identifier.

---

## Phase 3: Native Library Extraction

The `.aar` is a ZIP file containing native libraries at `jni/<arch>/libMudraAndroid.so`.

```bash
mkdir extracted && cd extracted
unzip ../MudraAndroidSDK.aar
```

### What we found:
- `jni/arm64-v8a/libMudraAndroid.so` — 9.8MB, ARM64, **NOT STRIPPED**, **HAS DEBUG INFO**
- `jni/arm64-v8a/libTensorflowInference.so` — 82MB, TF Lite runtime
- `assets/*.tflite` — 9 TensorFlow Lite gesture/signal models

Only ARM64 architecture available (no x86_64).

---

## Phase 4: Native Library Disassembly

**Tool:** `aarch64-linux-gnu-objdump` (from `aarch64-linux-gnu-binutils` package)

### Step 1: Identify target functions

```bash
nm -D libMudraAndroid.so | grep firmware
# Found:
# 0xc3478 T get_firmware_command
# 0xc34f8 W Mudra::Computation::FirmwareCommands::getCommandBytes(FirmwareCommand)
# 0xca75c T Java_mudraAndroidSDK_model_Mudra_getFirmwareCommandBytes

strings libMudraAndroid.so | grep FirmwareCommand
# Found source path: C:\Projects\Mudra\Mudra.Shared\Computation\FimwareCommands.cpp
# (note: Mudra's own typo - "Fimware" not "Firmware")
```

### Step 2: Disassemble the getCommandBytes function

```bash
aarch64-linux-gnu-objdump -d --start-address=0xc34f8 --stop-address=0xc3b40 libMudraAndroid.so
```

### Step 3: Analyze the switch statement

The function is a giant switch/case on the opcode parameter (w1 register):

```
c3500: cmp w1, #0x34         ; bounds check: 52 max opcode
c350c: adrp x9, 52000        ; load jump table page
c3514: add x9, x9, #0x34c    ; jump table at VA 0x5234c
c351c: ldrh w11, [x9, x8, lsl #1]  ; load 16-bit offset for opcode
c3520: add x10, x10, x11, lsl #2   ; compute target = 0xc3528 + offset*4
c3524: br x10                       ; branch to case handler
```

### Step 4: Decode the jump table

Jump table at file offset `0x5234c`, 53 entries of 2 bytes each (little-endian unsigned halfwords). Each entry is a scaled offset from code base `0xc3528`.

```python
target_va = 0xc3528 + table[opcode] * 4
```

### Step 5: Extract command bytes from each case

Each case block follows one of four patterns:

**1-byte command:**
```asm
mov w0, #1          ; allocate 1 byte
bl  _Znwm           ; operator new(1)
mov w9, #VALUE      ; command byte
strb w9, [x0]       ; store single byte
```

**2-byte command:**
```asm
mov w0, #2          ; allocate 2 bytes
bl  _Znwm
mov w9, #VALUE      ; 16-bit value (little-endian halfword)
strh w9, [x0]       ; store as LE halfword → [lo, hi]
```

**3-byte enable command:**
```asm
mov w0, #3          ; allocate 3 bytes
bl  _Znwm
mov w9, #VALUE      ; 16-bit value for bytes[0:1]
mov w10, #1         ; enable flag
strh w9, [x0]       ; bytes[0:1] = VALUE as LE
strb w10, [x0, #2]  ; byte[2] = 0x01
```

**3-byte disable command:**
```asm
mov w0, #3
bl  _Znwm
mov w9, #VALUE
strb wzr, [x0, #2]  ; byte[2] = 0x00
strh w9, [x0]       ; bytes[0:1] = VALUE as LE
```

**5-byte command:**
```asm
mov w0, #5          ; allocate 5 bytes
bl  _Znwm
mov w9, #VALUE      ; command identifier
stur wzr, [x0, #1]  ; bytes[1:4] = 0x00000000
strb w9, [x0]       ; byte[0] = VALUE
```

### Step 6: Automated extraction

A Python script reads the jump table from the binary, follows each case to its handler, decodes the ARM64 MOV immediate instructions to get the values, and determines the format from which exit handler is branched to.

**File offset mapping:** `.text` section has VA 0x6c60c at file offset 0x6b60c, so `file_offset = VA - 0x1000`.

### Validation

Cross-referenced extracted bytes against known values from the Python SDK source:
- `STOP_ADVERTISING_BYTES = bytes([0x0a, 0x01])` → opcode 37 = `[0x0a, 0x01]` ✓
- `RESET_FUEL_GAUGE_BYTES = bytes([0x93, 0x00])` → opcode 27 = `[0x93, 0x00]` ✓

---

## Reproducing This Work

To re-extract from a newer SDK version:

1. Download the `.aar` from the Mudra Android SDK repository
2. `unzip` it, find `jni/arm64-v8a/libMudraAndroid.so`
3. Install `aarch64-linux-gnu-binutils`
4. `nm -D` to find `getCommandBytes` address
5. `objdump -d` the function
6. Look for the `cmp w1, #N` (N = max opcode, gives table size)
7. Find the `adrp` + `add` that compute the jump table address
8. Dump the jump table (N+1 entries of 2 bytes)
9. For each entry, follow the branch and read the `mov w9, #VALUE` and allocation size

The command format has been stable across Python and Android SDK versions. If Mudra adds new commands, they will appear as higher opcodes with the same encoding patterns.
