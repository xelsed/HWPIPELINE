import sqlite3

conn = sqlite3.connect('pipeline.db')
conn.execute('INSERT INTO sources (name, type, enabled) VALUES (?, ?, ?)', 
             ('ICM 2025', 'github_itp', 1))
conn.commit()
print('Source created')

# Verify
sources = conn.execute('SELECT * FROM sources').fetchall()
print(f'Sources in DB: {sources}')
conn.close()
