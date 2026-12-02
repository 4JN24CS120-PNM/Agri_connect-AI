import sqlite3

conn = sqlite3.connect('d:/AgriConnect-AI/backend/agriconnect.db')
cursor = conn.cursor()

test_domains = (
    '@kisan.in',
    '@karnatakaagromart.com',
    '@anandlogistics.in',
    '@hubballicoldstorage.com',
    '@agriconnect.org',
    '@mandibuyers.in',
    '@equip.in',
    '@agriconnect.demo'
)

cursor.execute('SELECT id, name, email, mobile, role FROM users')
all_users = cursor.fetchall()

genuine_users = []
test_users = []

for u in all_users:
    email = u[2] or ''
    if any(email.endswith(d) or d in email for d in test_domains):
        test_users.append(u)
    else:
        genuine_users.append(u)

print(f"Genuine users count: {len(genuine_users)}")
for u in genuine_users:
    print("  GENUINE:", u)

print(f"\nGenerated test users count: {len(test_users)}")
