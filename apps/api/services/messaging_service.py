"""
Colony.OS — Messaging Service
Handles outbound communications (Email, WhatsApp, LinkedIn).
Integrated with the ActionAuthorization gate.
"""
from typing import Optional, List
import json
from loguru import logger
from prisma import Prisma

class MessagingService:
    def __init__(self, db: Prisma):
        self.db = db

    async def send_email(self, tenant_id: str, to_email: str, subject: str, body: str):
        """
        Sends an email to a contact. 
        In production, this would use Resend, SendGrid, or AWS SES.
        """
        logger.info(f"[MSG] Sending Email to {to_email} | Subject: {subject}")
        # MOCK SEND
        success = True 
        
        # Log the communication to the CRM timeline
        await self._log_comms(
            tenant_id=tenant_id,
            channel="EMAIL",
            recipient=to_email,
            subject=subject,
            body=body,
            status="SENT" if success else "FAILED"
        )
        return success

    async def send_whatsapp(self, tenant_id: str, to_phone: str, message: str):
        """
        Sends a WhatsApp message via Twilio or Meta API.
        """
        logger.info(f"[MSG] Sending WhatsApp to {to_phone} | Msg: {message[:50]}...")
        # MOCK SEND
        success = True
        
        await self._log_comms(
            tenant_id=tenant_id,
            channel="WHATSAPP",
            recipient=to_phone,
            body=message,
            status="SENT" if success else "FAILED"
        )
        return success

    async def _log_comms(self, tenant_id: str, channel: str, recipient: str, body: str, subject: str = None, status: str = "SENT"):
        """
        Internal: Records outbound comms in the database for the CRM timeline.
        """
        try:
            # We look for a contact with this email/phone to link the comms
            contact = None
            if "@" in recipient:
                contact = await self.db.crmcontact.find_unique(where={"tenantId_email": {"tenantId": tenant_id, "email": recipient}})
            
            # TODO: Create a 'Communication' model in Prisma schema if it doesn't exist.
            # For now, we'll store it as an 'Agent Memory' with a special type.
            await self.db.execute_raw(
                'INSERT INTO "agent_memories" ("id", "tenant_id", "content", "metadata") '
                'VALUES (gen_random_uuid(), $1, $2, $3)',
                tenant_id,
                f"Outbound {channel} to {recipient}: {subject or ''} {body[:100]}",
                json.dumps({
                    "type": "outbound_comms",
                    "channel": channel,
                    "recipient": recipient,
                    "status": status,
                    "contact_id": contact.id if contact else None
                })
            )
        except Exception as e:
            logger.error(f"[MSG] Failed to log comms: {e}")
