# N8N Workflow Bulk Search & Replace

A command-line tool that performs bulk find-and-replace operations across all workflows in an N8N instance. Useful for updating model IDs, API endpoints, URLs, or any other string values that appear in workflow JSON.

## Features

- **Arbitrary Search & Replace**: Find and replace any string across all workflows
- **Multiple Replacements**: Many-to-one or paired find/replace in a single run
- **Dry Run Mode**: Preview changes before applying (default)
- **Cloudflare Support**: Works with N8N instances behind Cloudflare Access
- **Rich Console Output**: Beautiful progress tracking and reporting
- **Safe Operations**: Confirmation prompts and error handling

## Quick Start

1. Clone and install:
```bash
git clone <repo-url>
cd N8N-LLM-Workflow-Bulk-Updater
pip install -r requirements.txt
```

2. Configure `.env`:
```bash
cp .env.example .env
# Edit .env with your N8N details
```

3. Run:
```bash
# Preview changes (dry run)
python bulk_updater.py --find "old-string" --replace "new-string"

# Apply changes
python bulk_updater.py --find "old-string" --replace "new-string" --live
```

## Configuration

### Environment Variables

Create a `.env` file with the following variables:

```env
# N8N API Configuration
N8N_API_KEY=your_n8n_api_key_here
N8N_BASE_URL=your_n8n_instance_url_here

# Cloudflare Access Headers (if using Cloudflare authentication)
CF_ACCESS_CLIENT_ID=your_cf_client_id_here
CF_ACCESS_CLIENT_SECRET=your_cf_client_secret_here
```

### Getting Your N8N API Key

1. Log into your N8N instance
2. Go to **Settings** → **Personal** → **API Keys**
3. Click **Create API Key**
4. Copy the generated key to your `.env` file

**Note**: N8N uses a custom header format `X-N8N-API-KEY` (not standard Bearer tokens).

## Usage Examples

### Single replacement
```bash
python bulk_updater.py --find "openai/gpt-4o-mini" --replace "openai/gpt-5-mini"
```

### Many-to-one (multiple finds, one replacement)
```bash
python bulk_updater.py \
  --find "openai/gpt-3.5-turbo" \
  --find "openai/gpt-4o-mini" \
  --find "openai/gpt-4.1-mini" \
  --replace "openai/gpt-5-mini"
```

### Paired replacements (each find gets its own replace)
```bash
python bulk_updater.py \
  --find "old-api.example.com" --replace "new-api.example.com" \
  --find "v1/endpoint" --replace "v2/endpoint" \
  --live
```

### Sample Output (dry run)
```
🚀 Starting bulk search & replace:
   openai/gpt-4o-mini → openai/gpt-5-mini
📍 Target instance: https://n8n.example.com
🔍 Running in DRY RUN mode - no changes will be made
✅ Successfully connected to N8N API
📋 Found 86 workflows

                 Workflows to Update
┏━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━┳━━━━━━━━┳━━━━━━━━━━━━━━━┓
┃ Name         ┃ ID           ┃ Active ┃ Matches Found ┃
┡━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━╇━━━━━━━━╇━━━━━━━━━━━━━━━┩
│ My Workflow  │ abc123...    │ Yes    │ openai/gpt-…  │
└──────────────┴──────────────┴────────┴───────────────┘

📊 Found 1 workflows to update
🔍 DRY RUN COMPLETE - Use --live to apply changes
```

## How It Works

1. **Connects** to your N8N instance using the API key
2. **Fetches** all workflows from your instance
3. **Scans** each workflow JSON for the search strings
4. **Replaces** found strings with their replacements
5. **Updates** workflows back to N8N with minimal required fields

The script performs find-and-replace on the serialized workflow JSON, ensuring all occurrences are updated.

## Troubleshooting

### 401 Unauthorized Error
- **Cause**: Invalid or missing N8N API key
- **Solution**:
  1. Verify your API key is correct in `.env`
  2. Ensure the API key hasn't expired
  3. Check that you have proper permissions in N8N

### Connection Issues
- **Cause**: Network connectivity or Cloudflare configuration
- **Solution**:
  1. Test your N8N instance URL in a browser
  2. If using Cloudflare Access, verify your client ID and secret
  3. Check if your N8N instance is accessible from your current network

### 400 Bad Request Error
- **Cause**: Invalid workflow data or API payload
- **Solution**: This is usually handled automatically by the script's payload formatting

### No Workflows Found
- **Cause**: No workflows contain the search strings
- **Solution**: Verify your `--find` values match exactly what appears in the workflow JSON

## Security Notes

- **API Keys**: Never commit your `.env` file to version control
- **Cloudflare Headers**: Keep CF access credentials secure
- **Private Directory**: The `private/` folder is gitignored for additional secrets

## File Structure

```
N8N-LLM-Workflow-Bulk-Updater/
├── bulk_updater.py          # Main script
├── test_connection.py       # Connection test utility
├── requirements.txt         # Python dependencies
├── .env.example             # Environment template
├── .env                     # Your secrets (gitignored)
├── .gitignore               # Git ignore rules
└── README.md                # This file
```
