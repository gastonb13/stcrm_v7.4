from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "mysql+pymysql://root:root@127.0.0.1:3306/stcrm2"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# ✅ ADD THIS
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()