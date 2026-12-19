# URL Shortener

Ye mera probation project hai. Lamba link daalo, chhota link milta hai, aur kitne clicks hue wo bhi dikhta hai.

Tech: Python (FastAPI), SQLite, HTML/CSS/JS

## Features
- Custom alias ya random code
- Link expiry
- Click count
- Link banane/delete karne ke liye secret key

## Run karne ke liye
1. `cd backend`
2. `pip install -r requirements.txt`
3. `.env.example` copy karke `.env` banao, apna `ADMIN_SECRET` likho
4. `python -m uvicorn main:app --reload`
5. `frontend/index.html` ko Live Server se kholo

## Jo seekha
maine ye sikha ki CORS kya hai and mai fastapi keys ke sath phele baar kaam kiya
