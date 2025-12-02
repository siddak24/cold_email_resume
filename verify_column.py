from sqlalchemy import create_engine, text

DATABASE_URL = "sqlite:///./dev.db"

engine = create_engine(DATABASE_URL, echo=True)

with engine.connect() as conn:
    cols = conn.execute(text("PRAGMA table_info(recipients);")).fetchall()
    print("Columns in recipients table:")
    for col in cols:
        print(col)
    # Check if company_website exists
    column_names = [col[1] for col in cols]
    if 'company_website' in column_names:
        print("✓ company_website column exists.")
    else:
        print("✗ company_website column does not exist.")
