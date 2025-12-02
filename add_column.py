from sqlalchemy import create_engine, text

# Replace with your real DB URL (example for file sqlite)
DATABASE_URL = "sqlite:///./dev.db"  # <-- change this to match your config

engine = create_engine(DATABASE_URL, echo=True)

with engine.begin() as conn:
    # Add a nullable text column named company_website
    conn.execute(text('ALTER TABLE recipients ADD COLUMN company_website VARCHAR;'))
    print("Added column company_website (if it didn't already exist)")
