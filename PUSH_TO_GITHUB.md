# Push Danny Lite to GitHub — step by step

Tumhara GitHub username chahiye, repo ka naam `danny-lite` rakhna.

## 1. GitHub par repo banao (website se, 1 minute)
1. https://github.com/new kholo, login karo.
2. Repository name: `danny-lite`
3. Description: `Danny Lite — lightweight local laptop assistant for low-RAM laptops (16 GB, Intel UHD 620). Based on OpenJarvis chat-simple.`
4. Public rakho taaki baaki bhi use kar sakein.
5. **Add a README file / .gitignore / license — teeno ko UNCHECK karo**, kyunki ye files is folder mein pehle se hain.
6. Create repository dabao.

## 2. Laptop par push karo (PowerShell / Terminal)
Is folder `danny-lite/` mein jaakar ye commands chalao — `<username>` ki jagah apna GitHub username likho:

```bash
git init
git add .
git status
# Check karo: credentials.json / token.json list mein NAHI hone chahiye.
# Agar hain to: git rm --cached credentials.json token.json
git commit -m "Danny Lite v0.2.0 — lightweight local laptop assistant for low-RAM laptops"
git branch -M main
git remote add origin https://github.com/<username>/danny-lite.git
git push -u origin main
```

Pehli push par GitHub username + Personal Access Token (password ki jagah) maangega.
Token banane ke liye: GitHub > Settings > Developer settings > Personal access tokens > Tokens (classic) > Generate new token > `repo` tick karo.

## 3. Baad mein update karna ho to
```bash
git add .
git commit -m "Update: <kya badla>"
git push
```

## 4. Dusre log kaise use karenge
Wo repo kholenge > Code > Download ZIP, ya:
```bash
git clone https://github.com/<username>/danny-lite.git
cd danny-lite/lite
powershell -ExecutionPolicy Bypass -File install-danny.ps1
# phir run-danny.bat par double-click
```

## Kya push NAHI karna
- `credentials.json`, `token.json` — Gmail OAuth secrets, kabhi public mat karo.
- `__pycache__/`, `.venv/` — .gitignore mein pehle se hain.
- Upstream ka poora 148 MB clone — is repo mein nahi hai, zaroorat bhi nahi.

## Credit / License
Ye project OpenJarvis (https://github.com/open-jarvis/OpenJarvis, Apache 2.0) ke chat-simple hisse ka trimmed re-implementation hai. Original credit README aur LICENSE mein hai — usko mat hatana.
