from datetime import datetime
from app.schemas.link import LinkCreate, LinkUpdate
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from app.services.security import get_current_user
from app.core.database import get_db
from app.core.redis_client import redis_client
from app.models.user import User
from app.models.link import Link
from app.schemas.user import UserCreate, UserLogin
from app.schemas.link import LinkCreate
from app.services.security import (
    hash_password,
    verify_password,
    create_access_token,
    generate_short_code,
    get_current_user,
    get_current_user_optional
)

router = APIRouter()


@router.get("/health")
def health_check():
    return {"status": "ok"}


@router.post("/register")
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.username == user.username).first()

    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")

    new_user = User(
        username=user.username,
        password=hash_password(user.password)
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": "User registered successfully"}


@router.post("/login")
def login_user(user: UserLogin, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.username == user.username).first()

    if not existing_user:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    if not verify_password(user.password, existing_user.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = create_access_token(existing_user.username)

    return {
        "access_token": token,
        "token_type": "bearer"
    }


@router.post("/links/shorten")
def create_short_link(
    link: LinkCreate,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_current_user_optional)
):
    short_code = link.custom_alias if link.custom_alias else generate_short_code()

    existing_link = db.query(Link).filter(Link.short_code == short_code).first()
    if existing_link:
        raise HTTPException(status_code=400, detail="Short code already exists")

    new_link = Link(
        original_url=str(link.original_url),
        short_code=short_code,
        expires_at=link.expires_at,
        user_id=current_user.id if current_user else None
    )

    db.add(new_link)
    db.commit()
    db.refresh(new_link)

    return {
        "original_url": new_link.original_url,
        "short_code": new_link.short_code,
        "short_url": f"http://localhost:8000/links/{new_link.short_code}",
        "expires_at": new_link.expires_at
    }

@router.get("/links/search")
def search_link_by_original_url(original_url: str, db: Session = Depends(get_db)):
    links = db.query(Link).filter(Link.original_url == original_url).all()

    if not links:
        raise HTTPException(status_code=404, detail="Link not found")

    return [
        {
            "id": link.id,
            "original_url": link.original_url,
            "short_code": link.short_code,
            "short_url": f"http://localhost:8000/links/{link.short_code}",
            "created_at": link.created_at,
            "expires_at": link.expires_at,
            "user_id": link.user_id
        }
        for link in links
    ]

@router.get("/links/{short_code}")
def redirect_link(short_code: str, db: Session = Depends(get_db)):
    cached_url = redis_client.get(short_code)

    if cached_url:
        link = db.query(Link).filter(Link.short_code == short_code).first()
        if link:
            link.click_count += 1
            link.last_accessed_at = datetime.utcnow()
            db.commit()

        return RedirectResponse(url=cached_url)

    link = db.query(Link).filter(Link.short_code == short_code).first()

    if not link:
        raise HTTPException(status_code=404, detail="Link not found")

    if link.expires_at and link.expires_at < datetime.utcnow():
        db.delete(link)
        db.commit()
        redis_client.delete(short_code)
        raise HTTPException(status_code=404, detail="Link has expired")

    link.click_count += 1
    link.last_accessed_at = datetime.utcnow()
    db.commit()

    redis_client.set(short_code, link.original_url)

    return RedirectResponse(url=link.original_url)


@router.get("/links/{short_code}/stats")
def link_stats(short_code: str, db: Session = Depends(get_db)):
    link = db.query(Link).filter(Link.short_code == short_code).first()

    if not link:
        raise HTTPException(status_code=404, detail="Link not found")

    return {
        "original_url": link.original_url,
        "short_code": link.short_code,
        "created_at": link.created_at,
        "click_count": link.click_count,
        "last_accessed_at": link.last_accessed_at,
        "expires_at": link.expires_at
    }

@router.put("/links/{short_code}")
def update_link(
    short_code: str,
    link_update: LinkUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    link = db.query(Link).filter(Link.short_code == short_code).first()

    if not link:
        raise HTTPException(status_code=404, detail="Link not found")

    if link.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    link.original_url = str(link_update.original_url)
    db.commit()

    redis_client.delete(short_code)

    return {"message": "Link updated"}

@router.delete("/links/{short_code}")
def delete_link(
    short_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    link = db.query(Link).filter(Link.short_code == short_code).first()

    if not link:
        raise HTTPException(status_code=404, detail="Link not found")

    if link.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    db.delete(link)
    db.commit()

    redis_client.delete(short_code)

    return {"message": "Link deleted"}

