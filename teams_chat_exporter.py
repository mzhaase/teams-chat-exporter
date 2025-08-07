#!/usr/bin/env python3
"""
Microsoft Teams Chat Exporter

This script exports Microsoft Teams chat messages using the Microsoft Graph API.
It can export an entire chat conversation starting from the beginning.

Requirements:
- msgraph-sdk
- azure-identity
- python-dotenv

Setup:
1. Create a new app registration in Azure AD
2. Grant the following permissions:
   - Chat.Read (Delegated or Application)
   - ChatMessage.Read (Delegated or Application)
   - User.Read.All (Application - if using app permissions)
3. Set up environment variables or update the credentials section below
"""

import asyncio
import json
import logging
import os
import hashlib
import time
import uuid
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from azure.identity import ClientSecretCredential, InteractiveBrowserCredential, DeviceCodeCredential
from msgraph import GraphServiceClient
from kiota_abstractions.api_error import APIError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('teams_export.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class CustomJSONEncoder(json.JSONEncoder):
    """Custom JSON encoder to handle UUID and datetime objects."""
    
    def default(self, obj):
        if isinstance(obj, uuid.UUID):
            return str(obj)
        elif hasattr(obj, 'isoformat'):  # datetime objects
            return obj.isoformat()
        return super().default(obj)

def safe_json_dumps(obj, **kwargs):
    """Safe JSON dumps with custom encoder."""
    return json.dumps(obj, cls=CustomJSONEncoder, **kwargs)

class TeamsChatsExporter:
    """Export Microsoft Teams chat messages using Graph API."""
    
    def __init__(self):
        """Initialize the Teams chat exporter."""
        self.client = None
        self._audit_log = []
        self._raw_responses = []
        self._setup_client()
    
    def _log_api_call(self, endpoint: str, response_data: Any, request_time: float, request_id: str = None):
        """Log API call details for audit trail."""
        response_json = self._serialize_response(response_data)
        response_hash = hashlib.sha256(
            safe_json_dumps(response_json, sort_keys=True).encode('utf-8')
        ).hexdigest()
        
        audit_entry = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'request_id': request_id or hashlib.md5(f"{endpoint}{time.time()}".encode()).hexdigest()[:8],
            'endpoint': endpoint,
            'request_duration_ms': round((time.time() - request_time) * 1000, 2),
            'response_hash': response_hash,
            'response_size_bytes': len(safe_json_dumps(response_json)),
            'response_item_count': self._count_items(response_data)
        }
        
        # Store raw response for verification
        raw_response_entry = {
            'request_id': audit_entry['request_id'],
            'endpoint': endpoint,
            'timestamp': audit_entry['timestamp'],
            'raw_response': response_json,
            'response_hash': response_hash
        }
        
        self._audit_log.append(audit_entry)
        self._raw_responses.append(raw_response_entry)
        
        logger.info(f"API call logged: {endpoint} - Hash: {response_hash[:16]}... - Items: {audit_entry['response_item_count']}")
        
    def _serialize_response(self, response_data: Any) -> Dict:
        """Convert response object to serializable dictionary."""
        if response_data is None:
            return {}
        
        if hasattr(response_data, '__dict__'):
            result = {}
            for key, value in response_data.__dict__.items():
                if key.startswith('_'):
                    continue
                try:
                    if hasattr(value, '__dict__'):
                        result[key] = self._serialize_response(value)
                    elif isinstance(value, list):
                        result[key] = [self._serialize_response(item) for item in value]
                    elif hasattr(value, 'isoformat'):  # datetime objects
                        result[key] = value.isoformat()
                    elif isinstance(value, uuid.UUID):  # UUID objects
                        result[key] = str(value)
                    else:
                        result[key] = value
                except Exception as e:
                    result[key] = f"<serialization_error: {str(e)}>"
            return result
        elif isinstance(response_data, list):
            return [self._serialize_response(item) for item in response_data]
        elif isinstance(response_data, uuid.UUID):
            return str(response_data)
        else:
            return response_data
    
    def _count_items(self, response_data: Any) -> int:
        """Count items in response for audit purposes."""
        if response_data is None:
            return 0
        if hasattr(response_data, 'value') and isinstance(response_data.value, list):
            return len(response_data.value)
        elif isinstance(response_data, list):
            return len(response_data)
        else:
            return 1
    
    def _generate_content_hash(self, content: Any) -> str:
        """Generate SHA-256 hash of content for integrity verification."""
        content_str = safe_json_dumps(content, sort_keys=True)
        return hashlib.sha256(content_str.encode('utf-8')).hexdigest()
    
    def _setup_client(self):
        """Set up the Microsoft Graph client with authentication."""
        # Option 1: Client Secret Credential (for app-only access)
        # Uncomment and configure for production apps
        # credential = ClientSecretCredential(
        #     tenant_id=os.getenv('AZURE_TENANT_ID'),
        #     client_id=os.getenv('AZURE_CLIENT_ID'),
        #     client_secret=os.getenv('AZURE_CLIENT_SECRET')
        # )
        # scopes = ['https://graph.microsoft.com/.default']
        
        # Option 2: Interactive Browser Credential (for user delegated access)
        # Best for desktop applications
        credential = InteractiveBrowserCredential(
            client_id=os.getenv('AZURE_CLIENT_ID', 'YOUR_CLIENT_ID'),
            tenant_id=os.getenv('AZURE_TENANT_ID', 'YOUR_TENANT_ID'),
        )
        scopes = [
            'https://graph.microsoft.com/Chat.Read',
            'https://graph.microsoft.com/ChatMessage.Read',
            'https://graph.microsoft.com/User.Read'
        ]
        
        # Option 3: Device Code Credential (for headless environments)
        # credential = DeviceCodeCredential(
        #     client_id=os.getenv('AZURE_CLIENT_ID'),
        #     tenant_id=os.getenv('AZURE_TENANT_ID'),
        # )
        
        self.client = GraphServiceClient(credentials=credential, scopes=scopes)
        logger.info("Graph client initialized successfully")
    
    async def get_user_chats(self) -> List[Dict[str, Any]]:
        """Get all chats for the authenticated user."""
        try:
            request_start = time.time()
            endpoint = "/me/chats"
            
            chats_response = await self.client.me.chats.get()
            self._log_api_call(endpoint, chats_response, request_start)
            
            chats = []
            
            if chats_response and chats_response.value:
                for chat in chats_response.value:
                    chat_info = {
                        'id': chat.id,
                        'topic': chat.topic,
                        'chatType': chat.chat_type,
                        'createdDateTime': chat.created_date_time.isoformat() if chat.created_date_time else None,
                        'lastUpdatedDateTime': chat.last_updated_date_time.isoformat() if chat.last_updated_date_time else None
                    }
                    chats.append(chat_info)
                
                logger.info(f"Found {len(chats)} chats")
            
            return chats
            
        except APIError as e:
            logger.error(f"Error fetching chats: {e}")
            return []
    
    async def get_chat_members(self, chat_id: str) -> List[Dict[str, Any]]:
        """Get members of a specific chat."""
        try:
            request_start = time.time()
            endpoint = f"/me/chats/{chat_id}/members"
            
            members_response = await self.client.me.chats.by_chat_id(chat_id).members.get()
            self._log_api_call(endpoint, members_response, request_start)
            
            members = []
            
            if members_response and members_response.value:
                for member in members_response.value:
                    # Handle different member types safely
                    member_info = {
                        'id': getattr(member, 'id', None),
                        'displayName': getattr(member, 'display_name', 'Unknown'),
                        'userId': getattr(member, 'user_id', None),
                        'email': getattr(member, 'email', None),
                        'roles': getattr(member, 'roles', []),
                        'memberType': type(member).__name__
                    }
                    
                    # Try to get additional user info if available
                    if hasattr(member, 'user') and member.user:
                        member_info.update({
                            'userPrincipalName': getattr(member.user, 'user_principal_name', None),
                            'userDisplayName': getattr(member.user, 'display_name', None),
                            'userId': getattr(member.user, 'id', member_info['userId'])
                        })
                    
                    members.append(member_info)
            
            return members
            
        except APIError as e:
            logger.error(f"Error fetching chat members for {chat_id}: {e}")
            return []
    
    async def get_chat_messages(self, chat_id: str, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Get all messages from a specific chat.
        
        Args:
            chat_id: The ID of the chat
            limit: Maximum number of messages to retrieve (None for all)
        """
        try:
            messages = []
            page_count = 0
            
            request_start = time.time()
            endpoint = f"/me/chats/{chat_id}/messages"
            
            messages_response = await self.client.me.chats.by_chat_id(chat_id).messages.get()
            self._log_api_call(f"{endpoint}?page={page_count}", messages_response, request_start)
            
            while messages_response:
                if messages_response.value:
                    for message in messages_response.value:
                        # Handle the 'from' field safely
                        from_info = None
                        if message.from_:
                            from_info = {
                                'user': {
                                    'id': None,
                                    'displayName': None,
                                    'userPrincipalName': None
                                }
                            }
                            
                            # Handle different identity types
                            if hasattr(message.from_, 'user') and message.from_.user:
                                user = message.from_.user
                                from_info['user'] = {
                                    'id': getattr(user, 'id', None),
                                    'displayName': getattr(user, 'display_name', None),
                                    'userPrincipalName': getattr(user, 'user_principal_name', None)
                                }
                            elif hasattr(message.from_, 'application') and message.from_.application:
                                # Handle application/bot messages
                                app = message.from_.application
                                from_info['application'] = {
                                    'id': getattr(app, 'id', None),
                                    'displayName': getattr(app, 'display_name', None)
                                }
                            
                        message_info = {
                            'id': message.id,
                            'messageType': message.message_type,
                            'createdDateTime': message.created_date_time.isoformat() if message.created_date_time else None,
                            'lastModifiedDateTime': message.last_modified_date_time.isoformat() if message.last_modified_date_time else None,
                            'deletedDateTime': message.deleted_date_time.isoformat() if message.deleted_date_time else None,
                            'subject': message.subject,
                            'summary': message.summary,
                            'importance': message.importance,
                            'locale': message.locale,
                            'webUrl': message.web_url,
                            'from': from_info,
                            'body': {
                                'contentType': message.body.content_type if message.body else None,
                                'content': message.body.content if message.body else None
                            },
                            'attachments': [],
                            'mentions': [],
                            'reactions': []
                        }
                        
                        # Handle attachments
                        if message.attachments:
                            for attachment in message.attachments:
                                attachment_info = {
                                    'id': attachment.id,
                                    'contentType': attachment.content_type,
                                    'contentUrl': attachment.content_url,
                                    'content': attachment.content,
                                    'name': attachment.name,
                                    'thumbnailUrl': attachment.thumbnail_url
                                }
                                message_info['attachments'].append(attachment_info)
                        
                        # Handle mentions safely
                        if message.mentions:
                            for mention in message.mentions:
                                mention_info = {
                                    'id': getattr(mention, 'id', None),
                                    'mentionText': getattr(mention, 'mention_text', None),
                                    'mentioned': None
                                }
                                
                                # Handle mentioned entity safely
                                if hasattr(mention, 'mentioned') and mention.mentioned:
                                    mentioned_info = {}
                                    
                                    # Handle user mentions
                                    if hasattr(mention.mentioned, 'user') and mention.mentioned.user:
                                        user = mention.mentioned.user
                                        mentioned_info['user'] = {
                                            'id': getattr(user, 'id', None),
                                            'displayName': getattr(user, 'display_name', None),
                                            'userPrincipalName': getattr(user, 'user_principal_name', None)
                                        }
                                    
                                    # Handle other mention types (conversation, etc.)
                                    mentioned_info['type'] = type(mention.mentioned).__name__
                                    mention_info['mentioned'] = mentioned_info
                                
                                message_info['mentions'].append(mention_info)
                        
                        # Handle reactions safely
                        if message.reactions:
                            for reaction in message.reactions:
                                reaction_info = {
                                    'reactionType': getattr(reaction, 'reaction_type', None),
                                    'createdDateTime': reaction.created_date_time.isoformat() if getattr(reaction, 'created_date_time', None) else None,
                                    'user': None
                                }
                                
                                # Handle reaction user safely
                                if hasattr(reaction, 'user') and reaction.user:
                                    reaction_info['user'] = {
                                        'id': getattr(reaction.user, 'id', None),
                                        'displayName': getattr(reaction.user, 'display_name', None),
                                        'userPrincipalName': getattr(reaction.user, 'user_principal_name', None)
                                    }
                                
                                message_info['reactions'].append(reaction_info)
                        
                        messages.append(message_info)
                        
                        # Check limit
                        if limit and len(messages) >= limit:
                            break
                
                # Check for more pages and limit
                if limit and len(messages) >= limit:
                    break
                    
                # Get next page if available
                if messages_response.odata_next_link:
                    page_count += 1
                    request_start = time.time()
                    messages_response = await self.client.me.chats.by_chat_id(chat_id).messages.with_url(
                        messages_response.odata_next_link
                    ).get()
                    self._log_api_call(f"{endpoint}?page={page_count}", messages_response, request_start)
                else:
                    break
            
            # Sort messages by creation time (oldest first)
            messages.sort(key=lambda x: x['createdDateTime'] or '1970-01-01T00:00:00Z')
            
            logger.info(f"Retrieved {len(messages)} messages from chat {chat_id}")
            return messages
            
        except APIError as e:
            logger.error(f"Error fetching messages for chat {chat_id}: {e}")
            return []
    
    async def export_chat(self, chat_id: str, output_file: str, include_members: bool = True):
        """
        Export a complete chat to a JSON file.
        
        Args:
            chat_id: The ID of the chat to export
            output_file: Path to the output JSON file
            include_members: Whether to include chat members information
        """
        try:
            logger.info(f"Starting export of chat {chat_id}")
            
            # Get chat information
            request_start = time.time()
            endpoint = f"/me/chats/{chat_id}"
            
            chat_response = await self.client.me.chats.by_chat_id(chat_id).get()
            self._log_api_call(endpoint, chat_response, request_start)
            
            chat_data = {
                'export_info': {
                    'exportedAt': datetime.now(timezone.utc).isoformat(),
                    'exportedBy': 'Teams Chat Exporter',
                    'version': '1.0'
                },
                'chat': {
                    'id': chat_response.id,
                    'topic': chat_response.topic,
                    'chatType': chat_response.chat_type,
                    'createdDateTime': chat_response.created_date_time.isoformat() if chat_response.created_date_time else None,
                    'lastUpdatedDateTime': chat_response.last_updated_date_time.isoformat() if chat_response.last_updated_date_time else None
                },
                'members': [],
                'messages': []
            }
            
            # Get members if requested
            if include_members:
                logger.info("Fetching chat members...")
                chat_data['members'] = await self.get_chat_members(chat_id)
            
            # Get all messages
            logger.info("Fetching chat messages...")
            chat_data['messages'] = await self.get_chat_messages(chat_id)
            
            # Generate content hash for integrity verification
            content_hash = self._generate_content_hash({
                'chat': chat_data['chat'],
                'members': chat_data['members'],
                'messages': chat_data['messages']
            })
            
            # Add comprehensive audit trail
            chat_data['audit_trail'] = {
                'api_calls': self._audit_log,
                'export_metadata': {
                    'content_hash': content_hash,
                    'export_hash': hashlib.sha256(
                        safe_json_dumps(chat_data['messages'], sort_keys=True).encode()
                    ).hexdigest(),
                    'total_api_calls': len(self._audit_log),
                    'total_messages': len(chat_data['messages']),
                    'total_members': len(chat_data['members']),
                    'graph_api_version': 'v1.0',
                    'exporter_version': '1.0',
                    'integrity_verification': {
                        'sha256_content': content_hash,
                        'export_timestamp': datetime.now(timezone.utc).isoformat(),
                        'chain_of_custody': [entry['request_id'] for entry in self._audit_log]
                    }
                }
            }
            
            # Save main export file
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(chat_data, f, indent=2, ensure_ascii=False, cls=CustomJSONEncoder)
            
            # Save separate audit file with raw API responses
            audit_file = output_file.replace('.json', '_audit.json')
            with open(audit_file, 'w', encoding='utf-8') as f:
                json.dump({
                    'audit_metadata': {
                        'export_file': output_file,
                        'content_hash': content_hash,
                        'audit_created': datetime.now(timezone.utc).isoformat(),
                        'total_api_calls': len(self._audit_log),
                        'raw_responses_count': len(self._raw_responses)
                    },
                    'api_audit_log': self._audit_log,
                    'raw_api_responses': self._raw_responses,
                    'integrity_hashes': {
                        'per_api_call': [
                            {
                                'request_id': entry['request_id'],
                                'endpoint': entry['endpoint'],
                                'response_hash': entry['response_hash']
                            } for entry in self._audit_log
                        ]
                    }
                }, f, indent=2, ensure_ascii=False, cls=CustomJSONEncoder)
            
            # Create integrity verification file
            verification_file = output_file.replace('.json', '_verification.txt')
            with open(verification_file, 'w', encoding='utf-8') as f:
                f.write("=== TEAMS CHAT EXPORT INTEGRITY VERIFICATION ===\n")
                f.write(f"Export File: {output_file}\n")
                f.write(f"Audit File: {audit_file}\n")
                f.write(f"Export Timestamp: {datetime.now(timezone.utc).isoformat()}\n")
                f.write(f"Content SHA-256: {content_hash}\n")
                f.write(f"Total API Calls: {len(self._audit_log)}\n")
                f.write(f"Total Messages: {len(chat_data['messages'])}\n")
                f.write(f"Chat ID: {chat_id}\n")
                f.write("\n=== API CALL CHAIN OF CUSTODY ===\n")
                for i, entry in enumerate(self._audit_log, 1):
                    f.write(f"{i:3d}. {entry['timestamp']} - {entry['endpoint']} - Hash: {entry['response_hash'][:16]}...\n")
                f.write("\n=== VERIFICATION INSTRUCTIONS ===\n")
                f.write("1. Verify content hash matches export file content\n")
                f.write("2. Check API call timestamps for chronological consistency\n")
                f.write("3. Validate response hashes in audit file\n")
                f.write("4. Ensure no gaps in request chain of custody\n")
            
            logger.info(f"Chat exported successfully to {output_file}")
            logger.info(f"Audit trail saved to {audit_file}")
            logger.info(f"Verification file saved to {verification_file}")
            logger.info(f"Total messages: {len(chat_data['messages'])}")
            logger.info(f"Total members: {len(chat_data['members'])}")
            logger.info(f"Content hash: {content_hash}")
            
        except APIError as e:
            logger.error(f"Error exporting chat {chat_id}: {e}")
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
    
    async def export_all_chats(self, output_dir: str = "exports"):
        """Export all user chats to separate JSON files."""
        try:
            # Create output directory
            os.makedirs(output_dir, exist_ok=True)
            
            # Get all chats
            chats = await self.get_user_chats()
            
            if not chats:
                logger.warning("No chats found to export")
                return
            
            # Export each chat
            for i, chat in enumerate(chats, 1):
                chat_id = chat['id']
                topic = chat['topic'] or f"Chat_{chat_id[:8]}"
                
                # Sanitize filename
                safe_topic = "".join(c for c in topic if c.isalnum() or c in (' ', '-', '_')).rstrip()
                output_file = os.path.join(output_dir, f"{i:03d}_{safe_topic}_{chat_id[:8]}.json")
                
                logger.info(f"Exporting chat {i}/{len(chats)}: {topic}")
                await self.export_chat(chat_id, output_file)
            
            logger.info(f"All chats exported to {output_dir}")
            
        except Exception as e:
            logger.error(f"Error exporting all chats: {e}")

async def main():
    """Main function to demonstrate usage."""
    exporter = TeamsChatsExporter()
    
    try:
        print("Microsoft Teams Chat Exporter")
        print("=" * 40)
        
        print("\n1. List all chats")
        print("2. Export a specific chat")
        print("3. Export all chats")
        
        choice = input("\nEnter your choice (1-3): ").strip()
        
        if choice == "1":
            # List all chats
            chats = await exporter.get_user_chats()
            if chats:
                print(f"\nFound {len(chats)} chats:")
                for i, chat in enumerate(chats, 1):
                    topic = chat['topic'] or "No topic"
                    chat_type = chat['chatType'] or "Unknown"
                    created = chat['createdDateTime'] or "Unknown"
                    print(f"{i:2d}. {topic} ({chat_type}) - Created: {created}")
                    print(f"    ID: {chat['id']}")
            else:
                print("No chats found")
        
        elif choice == "2":
            # Export specific chat
            chats = await exporter.get_user_chats()
            if not chats:
                print("No chats found")
                return
            
            print(f"\nSelect a chat to export (1-{len(chats)}):")
            for i, chat in enumerate(chats, 1):
                topic = chat['topic'] or "No topic"
                print(f"{i:2d}. {topic}")
            
            try:
                chat_index = int(input("\nEnter chat number: ")) - 1
                if 0 <= chat_index < len(chats):
                    selected_chat = chats[chat_index]
                    output_file = input("Enter output filename (e.g., chat_export.json): ").strip()
                    if not output_file:
                        output_file = f"chat_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                    
                    await exporter.export_chat(selected_chat['id'], output_file)
                else:
                    print("Invalid selection")
            except ValueError:
                print("Invalid input")
        
        elif choice == "3":
            # Export all chats
            output_dir = input("Enter output directory (default: exports): ").strip() or "exports"
            await exporter.export_all_chats(output_dir)
        
        else:
            print("Invalid choice")
    
    except KeyboardInterrupt:
        print("\nExport cancelled by user")
    except Exception as e:
        logger.error(f"Error in main: {e}")

if __name__ == "__main__":
    # Load environment variables from .env file if available
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    
    # Run the main function
    asyncio.run(main())
