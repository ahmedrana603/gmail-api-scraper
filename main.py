import os
import base64
from email import message_from_bytes
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

CLIENT_SECRET_PATH = r'YOUR_CLIENT_SECRET_FILE_PATH.json'  # Like 'C:/path/to/your/client_secret.json'
TOKEN_PATH = 'token.json'  

def get_gmail_service():
    creds = None

    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET_PATH, SCOPES) # Replace with your own client secret file path
            creds = flow.run_local_server(port=8000)
        with open(TOKEN_PATH, 'w') as token_file:
            token_file.write(creds.to_json())

    service = build('gmail', 'v1', credentials=creds)
    return service

def get_latest_emails(service, max_results=20):  
    result = service.users().messages().list(userId='me', maxResults=max_results).execute()
    messages = result.get('messages', [])
    emails = []

    for msg in messages:
        msg_data = service.users().messages().get(userId='me', id=msg['id'], format='full').execute()
        headers = msg_data['payload']['headers']

        email_info = {
            "Sender": "",
            "Sender mail": "",
            "Email Subject": "",
            "Body": ""
        }

        for header in headers:
            name = header['name']
            value = header['value']
            if name == 'From':
                if '<' in value:
                    email_info["Sender"] = value.split('<')[0].strip()
                    email_info["Sender mail"] = value.split('<')[1].replace('>', '').strip()
                else:
                    email_info["Sender mail"] = value.strip()
            elif name == 'Subject':
                email_info["Email Subject"] = value.strip()

        # Try extracting the plain body
        try:
            parts = msg_data['payload']['parts']
            for part in parts:
                if part['mimeType'] == 'text/plain':
                    body_data = part['body']['data']
                    decoded_body = base64.urlsafe_b64decode(body_data.encode('UTF-8')).decode('UTF-8')
                    email_info["Body"] = decoded_body.strip()
                    break
        except:
            try:
                body_data = msg_data['payload']['body']['data']
                decoded_body = base64.urlsafe_b64decode(body_data.encode('UTF-8')).decode('UTF-8')
                email_info["Body"] = decoded_body.strip()
            except:
                email_info["Body"] = " Body not found"

        emails.append(email_info)

    return emails

if __name__ == '__main__':
    gmail_service = get_gmail_service()
    emails = get_latest_emails(gmail_service, max_results=20)  

    for idx, email in enumerate(emails, 1):
        print(f"\n📩 Email {idx}")
        print(f"Sender         : {email['Sender']}")
        print(f"Sender Email   : {email['Sender mail']}")
        print(f"Subject        : {email['Email Subject']}")
        print(f"Body           : {email['Body'][:500]}...")
