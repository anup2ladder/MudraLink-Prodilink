#!/usr/bin/env python3
"""
Mudra Cloud API Client
======================

Reversed from: mudraAndroidSDK/cloud/RetrofitClientInterface.java
               mudraAndroidSDK/cloud/RetrofitClientInstance.java
               mudraAndroidSDK/enums/ServerType.java

Server URLs:
  Production: https://www.mudra-server.com/api/v1/
  Debug:      https://app.mudra-server.com/api/v1/

Auth: Bearer token from POST auth/signin

Usage:
  # Check latest firmware version (requires account)
  python mudra_cloud.py --email you@example.com --password yourpass firmware-latest

  # Download a specific firmware version
  python mudra_cloud.py --email you@example.com --password yourpass firmware-download 1.2.3

  # List firmware versions in a range
  python mudra_cloud.py --email you@example.com --password yourpass firmware-list 1.0.0 2.0.0

  # Get license info for an email (no auth needed)
  python mudra_cloud.py license-check you@example.com
"""

import argparse
import json
import os
import sys
from pathlib import Path

import requests

SERVERS = {
    "production": "https://www.mudra-server.com/api/v1/",
    "debug": "https://app.mudra-server.com/api/v1/",
}

LICENSE_URL = "https://www.mudra-server.com/api/v1/auth/getEmailLicenses"


class MudraCloudClient:
    def __init__(self, server="production"):
        self.base_url = SERVERS[server]
        self.token = None
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})

    def _auth_header(self):
        if not self.token:
            raise RuntimeError("Not authenticated. Call signin() first.")
        return {"Authorization": f"Bearer {self.token}"}

    def signin(self, email: str, password: str, platform: str = "linux") -> dict:
        """Authenticate and obtain a bearer token."""
        resp = self.session.post(
            f"{self.base_url}auth/signin",
            json={"email": email, "password": password, "platform": platform},
        )
        resp.raise_for_status()
        data = resp.json()
        self.token = data.get("token") or data.get("accessToken")
        return data

    def check_token(self) -> bool:
        """Check if current token is valid."""
        resp = self.session.get(
            f"{self.base_url}me/token",
            headers=self._auth_header(),
        )
        return resp.status_code == 200

    def get_user_info(self) -> dict:
        """Get current user info."""
        resp = self.session.get(
            f"{self.base_url}me",
            headers=self._auth_header(),
        )
        resp.raise_for_status()
        return resp.json()

    # === Firmware API ===

    def firmware_latest_version(self, version_filter: str = "") -> str:
        """Get the latest firmware version string."""
        resp = self.session.get(
            f"{self.base_url}firmwares/latestVersion",
            headers=self._auth_header(),
            params={"versionFilter": version_filter},
        )
        resp.raise_for_status()
        return resp.text.strip().strip('"')

    def firmware_version_list(self, earliest: str = "0.0.0", latest: str = "99.99.99") -> list:
        """List available firmware versions in a range."""
        resp = self.session.get(
            f"{self.base_url}firmwares/versionList",
            headers=self._auth_header(),
            params={"earliestVersion": earliest, "latestVersion": latest},
        )
        resp.raise_for_status()
        return resp.json()

    def firmware_version_details(self, version: str) -> str:
        """Get details for a specific firmware version."""
        resp = self.session.get(
            f"{self.base_url}firmwares/versionDetails",
            headers=self._auth_header(),
            params={"version": version},
        )
        resp.raise_for_status()
        return resp.text

    def firmware_download(self, version: str, output_path: str = None) -> str:
        """Download a firmware binary. Returns the output file path."""
        resp = self.session.get(
            f"{self.base_url}firmwares/{version}",
            headers=self._auth_header(),
            stream=True,
        )
        resp.raise_for_status()

        if output_path is None:
            output_path = f"mudra_firmware_{version}.bin"

        with open(output_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)

        size = os.path.getsize(output_path)
        return output_path, size

    # === License API (no auth needed) ===

    @staticmethod
    def check_email_licenses(email: str) -> dict:
        """Check what licenses an email has. No authentication required."""
        resp = requests.post(
            LICENSE_URL,
            json={"email": email},
            headers={"Content-Type": "application/json"},
        )
        resp.raise_for_status()
        return resp.json()


def main():
    parser = argparse.ArgumentParser(description="Mudra Cloud API Client")
    parser.add_argument("--server", choices=["production", "debug"], default="production")
    parser.add_argument("--email", help="Account email for authenticated endpoints")
    parser.add_argument("--password", help="Account password")

    sub = parser.add_subparsers(dest="command")

    # License check (no auth)
    p_license = sub.add_parser("license-check", help="Check licenses for an email")
    p_license.add_argument("check_email", help="Email to check")

    # Firmware latest
    sub.add_parser("firmware-latest", help="Get latest firmware version")

    # Firmware list
    p_list = sub.add_parser("firmware-list", help="List firmware versions")
    p_list.add_argument("earliest", nargs="?", default="0.0.0")
    p_list.add_argument("latest", nargs="?", default="99.99.99")

    # Firmware details
    p_details = sub.add_parser("firmware-details", help="Get firmware version details")
    p_details.add_argument("version", help="Version string")

    # Firmware download
    p_dl = sub.add_parser("firmware-download", help="Download firmware binary")
    p_dl.add_argument("version", help="Version to download")
    p_dl.add_argument("-o", "--output", help="Output file path")

    # User info
    sub.add_parser("user-info", help="Get user account info")

    # Probe (try all endpoints, report what works)
    sub.add_parser("probe", help="Probe API endpoints and report status")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    client = MudraCloudClient(server=args.server)

    # License check doesn't need auth
    if args.command == "license-check":
        try:
            result = MudraCloudClient.check_email_licenses(args.check_email)
            print(json.dumps(result, indent=2))
        except requests.HTTPError as e:
            print(f"Error: {e.response.status_code} {e.response.text}")
        return

    # Probe doesn't need auth initially
    if args.command == "probe":
        print("=== Mudra Server Probe ===")
        print(f"Server: {client.base_url}")

        # Test license endpoint
        print("\n[License Endpoint]")
        try:
            result = MudraCloudClient.check_email_licenses("test@test.com")
            print(f"  Status: ACCESSIBLE")
            print(f"  Response: {json.dumps(result)[:200]}")
        except Exception as e:
            print(f"  Status: {e}")

        # Test firmware endpoint without auth
        print("\n[Firmware Latest (no auth)]")
        try:
            resp = requests.get(f"{client.base_url}firmwares/latestVersion")
            print(f"  Status: {resp.status_code}")
            print(f"  Response: {resp.text[:200]}")
        except Exception as e:
            print(f"  Status: {e}")

        # Test with auth if provided
        if args.email and args.password:
            print(f"\n[Authentication]")
            try:
                data = client.signin(args.email, args.password)
                print(f"  Status: AUTHENTICATED")
                print(f"  Token: {client.token[:20]}..." if client.token else "  No token")

                print("\n[Firmware Latest (authenticated)]")
                try:
                    ver = client.firmware_latest_version()
                    print(f"  Latest version: {ver}")
                except Exception as e:
                    print(f"  Error: {e}")

                print("\n[Firmware Version List]")
                try:
                    versions = client.firmware_version_list()
                    print(f"  Found {len(versions)} versions")
                    for v in versions[:5]:
                        print(f"    {v}")
                except Exception as e:
                    print(f"  Error: {e}")

            except Exception as e:
                print(f"  Error: {e}")
        else:
            print("\n(Provide --email and --password to test authenticated endpoints)")
        return

    # All other commands need auth
    if not args.email or not args.password:
        print("Error: --email and --password required for this command")
        sys.exit(1)

    try:
        client.signin(args.email, args.password)
        print(f"Authenticated as {args.email}")
    except requests.HTTPError as e:
        print(f"Auth failed: {e.response.status_code} {e.response.text}")
        sys.exit(1)

    if args.command == "firmware-latest":
        ver = client.firmware_latest_version()
        print(f"Latest firmware: {ver}")

    elif args.command == "firmware-list":
        versions = client.firmware_version_list(args.earliest, args.latest)
        print(f"Found {len(versions)} firmware versions:")
        for v in versions:
            print(f"  {json.dumps(v)}")

    elif args.command == "firmware-details":
        details = client.firmware_version_details(args.version)
        print(details)

    elif args.command == "firmware-download":
        print(f"Downloading firmware {args.version}...")
        path, size = client.firmware_download(args.version, args.output)
        print(f"Saved to {path} ({size} bytes)")

    elif args.command == "user-info":
        info = client.get_user_info()
        print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
