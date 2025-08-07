#!/usr/bin/env python3
"""
Simple Teams Chat Exporter Example

A minimal example showing how to export Teams chats.
Modify the main() function to export specific chats.
"""

import asyncio
import json
from teams_chat_exporter import TeamsChatsExporter

async def export_specific_chat_example():
    """Example: Export a specific chat by manually providing the chat ID."""
    exporter = TeamsChatsExporter()
    
    # Replace with your actual chat ID
    chat_id = "YOUR_CHAT_ID_HERE"
    output_file = "my_chat_export.json"
    
    await exporter.export_chat(chat_id, output_file)
    print(f"Chat exported to {output_file}")

async def list_and_export_example():
    """Example: List chats and export the first one."""
    exporter = TeamsChatsExporter()
    
    # Get all chats
    chats = await exporter.get_user_chats()
    
    if not chats:
        print("No chats found")
        return
    
    # Print all chats
    print("Available chats:")
    for i, chat in enumerate(chats):
        topic = chat['topic'] or "No topic"
        print(f"{i}: {topic} (ID: {chat['id']})")
    
    # Export the first chat
    if chats:
        first_chat = chats[0]
        output_file = f"chat_{first_chat['id'][:8]}.json"
        await exporter.export_chat(first_chat['id'], output_file)
        print(f"First chat exported to {output_file}")

async def main():
    """Main function - choose your export method."""
    
    # Option 1: List chats first, then export
    await list_and_export_example()
    
    # Option 2: Export specific chat (uncomment and provide chat ID)
    # await export_specific_chat_example()

if __name__ == "__main__":
    asyncio.run(main())
