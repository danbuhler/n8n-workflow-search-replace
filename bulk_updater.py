#!/usr/bin/env python3
"""
N8N Workflow Bulk Search & Replace

Connects to an N8N instance and performs bulk find-and-replace operations
across all workflows. Useful for updating model IDs, API endpoints, URLs,
or any other string values that appear in workflow JSON.
"""

import os
import json
import argparse
import requests
from typing import List, Dict, Any, Tuple
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.progress import Progress
from rich.prompt import Confirm

# Load environment variables
load_dotenv()

console = Console()

class N8NWorkflowUpdater:
    def __init__(self, find_strings: List[str], replace_strings: List[str]):
        self.api_key = os.getenv('N8N_API_KEY')
        self.base_url = os.getenv('N8N_BASE_URL')
        self.cf_client_id = os.getenv('CF_ACCESS_CLIENT_ID')
        self.cf_client_secret = os.getenv('CF_ACCESS_CLIENT_SECRET')

        # Build replacement pairs
        if len(replace_strings) == 1:
            # Many-to-one: all find strings map to the single replace string
            self.replacements = [(f, replace_strings[0]) for f in find_strings]
        else:
            # Paired: each find string maps to its corresponding replace string
            self.replacements = list(zip(find_strings, replace_strings))

        self.find_strings = find_strings

        if not self.api_key or not self.base_url:
            raise ValueError("N8N_API_KEY and N8N_BASE_URL must be set in .env file")

        # Ensure base URL has proper format
        if not self.base_url.startswith('http'):
            self.base_url = f"https://{self.base_url}"
        if not self.base_url.endswith('/api/v1'):
            self.base_url = f"{self.base_url.rstrip('/')}/api/v1"

    def _get_headers(self) -> Dict[str, str]:
        """Get headers for API requests including Cloudflare access if configured."""
        headers = {
            'X-N8N-API-KEY': self.api_key,
            'Content-Type': 'application/json'
        }

        # Add Cloudflare headers if configured
        if self.cf_client_id and self.cf_client_secret:
            headers.update({
                'CF-Access-Client-Id': self.cf_client_id,
                'CF-Access-Client-Secret': self.cf_client_secret
            })

        return headers

    def test_connection(self) -> bool:
        """Test connection to N8N API."""
        try:
            response = requests.get(
                f"{self.base_url}/workflows",
                headers=self._get_headers(),
                timeout=10
            )
            response.raise_for_status()
            console.print("✅ Successfully connected to N8N API", style="green")
            return True
        except requests.exceptions.RequestException as e:
            console.print(f"❌ Failed to connect to N8N API: {e}", style="red")
            return False

    def get_all_workflows(self) -> List[Dict[str, Any]]:
        """Fetch all workflows from N8N."""
        try:
            response = requests.get(
                f"{self.base_url}/workflows",
                headers=self._get_headers()
            )
            response.raise_for_status()
            workflows = response.json().get('data', [])
            console.print(f"📋 Found {len(workflows)} workflows", style="blue")
            return workflows
        except requests.exceptions.RequestException as e:
            console.print(f"❌ Failed to fetch workflows: {e}", style="red")
            return []

    def workflow_contains_match(self, workflow: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Check if workflow contains any of the search strings."""
        workflow_json = json.dumps(workflow)
        found = []
        for find_str in self.find_strings:
            if find_str in workflow_json:
                found.append(find_str)
        return len(found) > 0, found

    def apply_replacements(self, workflow: Dict[str, Any]) -> Dict[str, Any]:
        """Apply all find/replace pairs to a workflow."""
        workflow_json = json.dumps(workflow)

        for find_str, replace_str in self.replacements:
            workflow_json = workflow_json.replace(find_str, replace_str)

        return json.loads(workflow_json)

    def save_workflow(self, workflow: Dict[str, Any]) -> bool:
        """Save updated workflow back to N8N."""
        try:
            workflow_id = workflow.get('id')
            if not workflow_id:
                console.print("❌ Workflow missing ID", style="red")
                return False

            # Create payload with required fields for N8N API
            update_payload = {
                'name': workflow.get('name'),
                'nodes': workflow.get('nodes'),
                'connections': workflow.get('connections'),
                'settings': workflow.get('settings', {})
            }

            response = requests.put(
                f"{self.base_url}/workflows/{workflow_id}",
                headers=self._get_headers(),
                json=update_payload
            )
            response.raise_for_status()
            return True
        except requests.exceptions.RequestException as e:
            console.print(f"❌ Failed to save workflow {workflow.get('name', 'Unknown')}: {e}", style="red")
            return False

    def run(self, dry_run: bool = True) -> None:
        """Run the bulk search and replace process."""
        # Display replacement pairs
        console.print("\n🚀 Starting bulk search & replace:")
        for find_str, replace_str in self.replacements:
            console.print(f"   {find_str} → {replace_str}")
        console.print(f"📍 Target instance: {self.base_url.replace('/api/v1', '')}")

        if dry_run:
            console.print("🔍 Running in DRY RUN mode - no changes will be made", style="yellow")

        # Test connection
        if not self.test_connection():
            return

        # Get all workflows
        workflows = self.get_all_workflows()
        if not workflows:
            return

        # Find workflows that contain matches
        workflows_to_update = []
        workflow_match_map = {}
        for workflow in workflows:
            has_match, found = self.workflow_contains_match(workflow)
            if has_match:
                workflows_to_update.append(workflow)
                workflow_match_map[workflow.get('id')] = found

        if not workflows_to_update:
            console.print("✅ No workflows found containing any search strings", style="green")
            return

        # Display summary table
        table = Table(title="Workflows to Update")
        table.add_column("Name", style="cyan")
        table.add_column("ID", style="magenta")
        table.add_column("Active", style="green")
        table.add_column("Matches Found", style="yellow")

        for workflow in workflows_to_update:
            workflow_id = workflow.get('id')
            found = workflow_match_map.get(workflow_id, [])
            table.add_row(
                workflow.get('name', 'Unnamed'),
                str(workflow_id or 'Unknown'),
                "Yes" if workflow.get('active', False) else "No",
                ", ".join(found)
            )

        console.print(table)
        console.print(f"\n📊 Found {len(workflows_to_update)} workflows to update")

        if dry_run:
            console.print("\n🔍 DRY RUN COMPLETE - Use --live to apply changes", style="yellow")
            return

        # Confirm before proceeding
        if not Confirm.ask(f"\nProceed with updating {len(workflows_to_update)} workflows?"):
            console.print("❌ Update cancelled", style="red")
            return

        # Update workflows
        updated_count = 0
        failed_count = 0

        with Progress() as progress:
            task = progress.add_task("Updating workflows...", total=len(workflows_to_update))

            for workflow in workflows_to_update:
                updated_workflow = self.apply_replacements(workflow)

                if self.save_workflow(updated_workflow):
                    updated_count += 1
                    console.print(f"✅ Updated: {workflow.get('name', 'Unknown')}", style="green")
                else:
                    failed_count += 1

                progress.update(task, advance=1)

        # Summary
        console.print(f"\n📊 Update Summary:")
        console.print(f"✅ Successfully updated: {updated_count}")
        console.print(f"❌ Failed to update: {failed_count}")

        if updated_count > 0:
            console.print(f"🎉 Bulk update completed! Updated {updated_count} workflows.", style="green")

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="N8N Workflow Bulk Search & Replace - Find and replace strings across all N8N workflows",
        epilog="Examples:\n"
               "  %(prog)s --find 'old-model' --replace 'new-model'\n"
               "  %(prog)s --find 'old1' --find 'old2' --replace 'new'\n"
               "  %(prog)s --find 'old1' --replace 'new1' --find 'old2' --replace 'new2' --live\n",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--find',
        action='append',
        required=True,
        help='String to search for (repeatable for multiple search strings)'
    )
    parser.add_argument(
        '--replace',
        action='append',
        required=True,
        help='Replacement string (one for all finds, or one per find)'
    )
    parser.add_argument(
        '--live',
        action='store_true',
        help='Apply changes (default is dry run)'
    )

    args = parser.parse_args()

    # Validate find/replace counts
    if len(args.replace) != 1 and len(args.replace) != len(args.find):
        console.print(
            f"❌ Error: --replace count ({len(args.replace)}) must be 1 or match --find count ({len(args.find)})",
            style="red"
        )
        return 1

    try:
        updater = N8NWorkflowUpdater(args.find, args.replace)
        updater.run(dry_run=not args.live)
    except Exception as e:
        console.print(f"❌ Error: {e}", style="red")
        return 1

    return 0

if __name__ == "__main__":
    exit(main())
