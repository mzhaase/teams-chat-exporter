# Teams Chat Exporter
A Python script for exporting Microsoft Teams chats. It also stores raw API responses for chain of evidence, but in my mind its a pretty weak evidence trail since MS does not sign its API responses.
If you have access to portal.azure.com and can create an App, you can export your chat histories without any further required permissions.

I don't take credit for this, as it was written by Claude Sonnet 4. However it works and may be helpful for you. This file was also mostly written by Claude, however I removed some bold claims about how great the tamper protection is. Prompts in the PROMPTS.md file.

I did not test every feature the LLM claims are in this, but the basic export works.


**Created by:** Claude Sonnet 4 (AI Assistant)

## 🚀 Features

### Core Functionality
- ✅ **Complete chat export** - Full message history from beginning
- ✅ **Multiple export options** - Single chat, all chats, or selective export
- ✅ **Rich data capture** - Messages, attachments, mentions, reactions, members (editors note: did not test attachments)
- ✅ **Robust error handling** - Handles different identity types and API quirks
- ✅ **Pagination support** - Automatically handles large chat histories

### 🔐 Evidence Preservation & Audit Trail
- ✅ **SHA-256 hashing** of every API response for tamper detection
- ✅ **Chain of custody** tracking with unique request IDs
- ✅ **Forensic audit logs** with precise UTC timestamps
- ✅ **Three-file export system**:
  - `chat_export.json` - Main data with embedded audit trail
  - `chat_export_audit.json` - Raw API responses and metadata  
  - `chat_export_verification.txt` - Human-readable integrity proof
- ✅ **Content integrity verification** - Detect any post-export modifications
- ✅ **API call documentation** - Complete record of all data retrieval operations

(editors note: MS does not sign its api responses and so theoretically you can still tamper with the chat logs. However at least you have a full trail of API responses which MS may be able to verify.)

### Authentication & Security
You will be redirected to the browser and sign in with your MS credentials.

# Teams Chat Exporter Setup Guide

## Prerequisites

1. **Python 3.8+** installed
2. **Azure AD App Registration** with proper permissions
3. **Microsoft 365 account** with Teams access

## Azure AD App Registration Setup

### Step 1: Create App Registration
1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to **Azure Active Directory** → **App registrations**
3. Click **New registration**
4. Enter application name (e.g., "Teams Chat Exporter")
5. Select account types (usually "Accounts in this organizational directory only")
6. Click **Register**

### Step 2: Configure Authentication
1. In your app registration, go to **Authentication**
2. Add a platform → **Mobile and desktop applications** (editors note: later it said to use "Public client" and that worked)
3. Add redirect URI: `http://localhost`

### Step 3: Grant API Permissions
1. Go to **API permissions**
2. Click **Add a permission** → **Microsoft Graph**
3. Select **Delegated permissions** and add:
   - `Chat.Read` - Read user chat messages
   - `Chat.ReadBasic` - Read user chat messages
   - `User.Read` - Read user profile

### Step 4: Create Client Secret
1. Go to **Certificates & secrets**
2. Click **New client secret**
3. Enter description and expiration
4. Copy the secret **value** (not ID)

### Step 5: Note Important Values
Copy these values from the **Overview** page:
- **Application (client) ID**
- **Directory (tenant) ID**
- **Client secret**

## Installation

1. **Clone or download the script**
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure .env file** with your Azure AD app values:
   ```
   AZURE_TENANT_ID=your-tenant-id
   AZURE_CLIENT_ID=your-client-id
   AZURE_CLIENT_SECRET=your-client-secret  # Optional for delegated access
   ```

## Usage

### Basic Usage
```bash
python3 teams_chat_exporter.py
```

### Authentication Methods

The script supports three authentication methods:
(editor note: I only tried the browser one)

#### 1. Interactive Browser (Default - Recommended for desktop)
- Opens browser for user login
- Best for personal use

#### 2. Device Code Flow
- Shows a code to enter on another device
- Good for headless/remote environments

#### 3. Client Secret (App-only access)
- Uses application credentials
- No user interaction required
- Requires `Chat.Read.All` and `ChatMessage.Read.All` application permissions
- Needs admin consent

### Script Features

1. **List all chats**: View all accessible chats
2. **Export specific chat**: Export a single chat to JSON
3. **Export all chats**: Export all chats to separate JSON files

### Output Format

The script now generates **three files** for each export:

#### 1. Main Export File (`chat_export.json`)
```json
{
  "export_info": {
    "exportedAt": "2025-08-07T10:30:00Z",
    "exportedBy": "Teams Chat Exporter",
    "version": "1.0"
  },
  "chat": {
    "id": "chat-id",
    "topic": "Chat Topic",
    "chatType": "oneOnOne",
    "createdDateTime": "2023-01-01T00:00:00Z",
    "lastUpdatedDateTime": "2023-12-07T10:00:00Z"
  },
  "members": [
    {
      "id": "member-id",
      "displayName": "John Doe",
      "userId": "user-id",
      "email": "john@example.com",
      "memberType": "AadUserConversationMember"
    }
  ],
  "messages": [
    {
      "id": "message-id",
      "messageType": "message",
      "createdDateTime": "2023-01-01T12:00:00Z",
      "from": {
        "user": {
          "displayName": "John Doe",
          "userPrincipalName": "john@example.com"
        }
      },
      "body": {
        "contentType": "html",
        "content": "<p>Hello world!</p>"
      },
      "attachments": [],
      "mentions": [],
      "reactions": []
    }
  ],
  "audit_trail": {
    "api_calls": [
      {
        "timestamp": "2025-08-07T10:30:00Z",
        "request_id": "abc12345",
        "endpoint": "/me/chats/19:abc123/messages",
        "response_hash": "sha256:def456...",
        "request_duration_ms": 245.67
      }
    ],
    "export_metadata": {
      "content_hash": "sha256:full_content_hash",
      "total_api_calls": 5,
      "integrity_verification": {
        "chain_of_custody": ["abc12345", "def67890"]
      }
    }
  }
}
```

#### 2. Audit File (`chat_export_audit.json`)
Contains raw API responses and detailed forensic metadata for verification.

#### 3. Verification File (`chat_export_verification.txt`)
Human-readable integrity proof with:
- Content hashes for tamper detection
- API call chain of custody
- Verification instructions
- Export metadata

## Permissions Reference

| Permission Type | Permission Name | Description |
|----------------|-----------------|-------------|
| Delegated | Chat.Read | Read user's chat messages |
| Delegated | Chat.ReadBasic | Read user's chat messages |
| Delegated | User.Read | Read user profile |
| Application | Chat.Read.All | Read all chat messages |
| Application | Chat.ReadBasic.All | Read all chat messages |
| Application | User.Read.All | Read all user profiles |

## 🔍 Evidence Verification

### Verifying Export Integrity

1. **Check Content Hash**
   ```bash
   # Verify the main export hasn't been tampered with
   python -c "
   import json, hashlib
   with open('chat_export.json') as f:
       data = json.load(f)
   content = {'chat': data['chat'], 'members': data['members'], 'messages': data['messages']}
   expected_hash = data['audit_trail']['export_metadata']['content_hash']
   actual_hash = hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()
   print('✅ Verified' if expected_hash == actual_hash else '❌ TAMPERED')
   "
   ```

2. **Validate API Call Chain**
   - Review timestamps in `_verification.txt` for chronological consistency
   - Check that all request IDs are unique and sequential
   - Verify response hashes match between audit log and raw responses

3. **Cross-Reference Data**
   - Compare message counts between audit metadata and actual messages
   - Verify all API endpoints were called as expected
   - Check for any gaps in the chain of custody

## 📋 Advanced Usage
(editors note: untested)

### Bulk Export with Custom Filtering
```python
# Example: Export only chats with specific keywords
import asyncio
from teams_chat_exporter import TeamsChatsExporter

async def export_filtered_chats():
    exporter = TeamsChatsExporter()
    chats = await exporter.get_user_chats()
    
    # Filter chats by topic
    filtered_chats = [chat for chat in chats if 'project' in (chat['topic'] or '').lower()]
    
    for chat in filtered_chats:
        await exporter.export_chat(chat['id'], f"project_chat_{chat['id'][:8]}.json")

asyncio.run(export_filtered_chats())
```

### Automated Verification Script
```python
# verify_export.py - Automated integrity verification
import json
import hashlib
import sys

def verify_export(export_file):
    with open(export_file) as f:
        data = json.load(f)
    
    # Check content hash
    content = {'chat': data['chat'], 'members': data['members'], 'messages': data['messages']}
    expected = data['audit_trail']['export_metadata']['content_hash']
    actual = hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()
    
    if expected == actual:
        print(f"✅ {export_file}: Content integrity verified")
        return True
    else:
        print(f"❌ {export_file}: Content has been tampered with!")
        return False

if __name__ == "__main__":
    verify_export(sys.argv[1])
```


## Troubleshooting

### Common Issues

1. **Authentication Failed**
   - Check client ID and tenant ID in your `.env` file
   - Ensure redirect URI is configured correctly (`http://localhost`)
   - Verify app permissions are granted

2. **Access Denied**
   - Check if admin consent was granted for delegated permissions
   - Verify user has access to the chats you're trying to export
   - Check if application permissions are needed for your use case

3. **No Chats Found**
   - User might not have any Teams chats or access to them
   - Check if user has Teams license and is active
   - Verify permissions are sufficient (`Chat.Read`, `Chat.ReadBasic`)

4. **Rate Limiting / Throttling**
   - Microsoft Graph has throttling limits (varies by tenant)
   - Script includes automatic retry logic with exponential backoff
   - Large exports might take considerable time (be patient)

### Error Handling Improvements

The script now includes comprehensive error handling for:
- Different Teams identity types (`TeamworkUserIdentity`, `AadUserConversationMember`, etc.)
- Missing or null attributes in API responses
- UUID and datetime serialization issues
- Network timeouts and API rate limits
- Large message histories with pagination

### Logs and Debugging

The script creates detailed logs:
- **`teams_export.log`** - Application logs with debug information
- **Audit trail** - Every API call logged with hash verification
- **Console output** - Real-time progress and status updates

## Security Notes

1. **Protect credentials**: Never commit `.env` files or credentials to version control
2. **Minimize permissions**: Only grant necessary permissions for your use case
3. **Secure storage**: Store exported data securely with appropriate access controls
4. **Regular cleanup**: Remove old client secrets and unused app registrations
5. **Monitor access**: Review app usage in Azure AD audit logs regularly
6. **Audit trail preservation**: Keep audit files alongside main exports for integrity verification
7. **Hash verification**: Regularly verify content hashes to detect tampering

## 🤝 Contributing

Gonna be honest probably not gonna check on this again.

## 📜 License

MIT - Use responsibly and in compliance with:
- Microsoft Terms of Service
- Your organization's policies  
- Applicable data protection laws
- Local privacy regulations

**Disclaimer**: Users are responsible for ensuring they have proper authorization to export chat data and comply with all applicable laws and regulations.

# Closing thoughts by the editor
Probably the most impressive thing an LLM has created for me, there was only a
single error in the original code, and it hallucinated some permission. Writing
this document and the PROMPTS.md file took longer than it creating the actual
code. From prompt to working code it was maybe 7 minutes.

Usually, using LLMs for anything other than boilerplate has been a complete
desaster for me. I guess if it is completely self contained it is much easier.

In the end I asked it to create this file and it stripped out the disclaimer that
I did not write this. Also, it "thought" its Claude Sonnet 3.5 for some reason.

It had very strong claims about how awesome the chain of evidence for this is,
which I removed from this document because I don't share them.