# Gmail — reliable sending: Gmail API (OAuth) — RECOMMENDED

Danny Lite ke `email send to ...` command sirf Gmail ka compose window
kholta hai (pre-filled). Ye **bhejte nahi** — Send tumhe dabana padta hai.
Agar tum chahte ho Danny khud email bheje (bina browser khole), to ye
**Gmail API** tareeqa hai. Ye Muse ke connector jaisa nahi hai — Muse me
pehle se connected account hota hai; yahan tumhe khud ek dafa OAuth setup
karna padega. Uske baad Danny local script se email bhej sakta hai.

## Ek dafa setup (15-20 minute, sirf ek dafa)

1. https://console.cloud.google.com/ kholo, naya project banao (jaise "Danny Lite").
2. Left menu: **APIs & Services > Library** > **Gmail API** search karo > **Enable**.
3. **APIs & Services > OAuth consent screen**: User type = External, app name
   likho, apni email add karo (Test users me apni Gmail add karna mat bhoolna).
4. **APIs & Services > Credentials > Create Credentials > OAuth client ID**
   > Application type = **Desktop app** > Create. JSON download karo.
5. JSON file ka naam `credentials.json` rakho aur `lite/` folder me rakho.
   **Ye file kabhi kisi ko mat bhejo, GitHub par mat daalo — isme secret hota hai.**
6. Terminal me (lite folder):
   ```
   pip install google-auth-oauthlib google-api-python-client
   python -c "from google_auth_oauthlib.flow import InstalledAppFlow; print('ok')"
   ```

## Pehli dafa login (ek dafa)

Ek chhoti script se pehli dafa Google login karo — browser khulega, tum
apni Gmail se Allow karoge, phir `token.json` ban jayega (local file).
Uske baad Danny bina browser ke email bhej sakta hai, jab tak token valid hai.

```python
# gmail_send.py (example — apni marzi se likho, ya mujhse banwa lo)
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import base64
from email.message import EmailMessage

SCOPES = ["https://www.googleapis.com/auth/gmail.send"]
creds = None
try:
    creds = Credentials.from_authorized_user_file("token.json", SCOPES)
except FileNotFoundError:
    pass
if not creds or not creds.valid:
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
        creds = flow.run_local_server(port=0)
    with open("token.json", "w") as f:
        f.write(creds.to_json())

msg = EmailMessage()
msg["To"] = "kisi@example.com"
msg["Subject"] = "Hello from Danny Lite"
msg.set_content("Ye email Danny Lite se bheji gayi.")
raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
build("gmail", "v1", credentials=creds).users().messages().send(
    userId="me", body={"raw": raw}).execute()
print("Email bhej di.")
```

## Limits

- Sirf **tumhari apni** Gmail se bhej sakta hai, jiska OAuth tumne kiya.
- Google kabhi-kabhi "unverified app" warning dikhata hai — Test user hone par Allow kar sakte ho.
- Daily sending limits Gmail ke hain (free account: ~500/day).
- Ye setup Danny Lite me **shamil nahi** hai — upar wali steps tumhe khud karni hain. Jab setup ho jaye, to batao — main `gmail_send.py` ko lite me jod dunga.
