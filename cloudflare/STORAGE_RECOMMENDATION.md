# Cloudflare Storage Recommendation

## Our Use Case
- University calendar with homework assignments
- Read-heavy (students viewing calendar)
- Structured relational data (courses → sections → weeks → assignments)
- Need to query by: date, week, instructor, course
- Deploy on Cloudflare Pages

---

## Cloudflare Storage Options Compared

| Product | Type | Best For | Our Fit |
|---------|------|----------|---------|
| **D1** | SQLite Database | Relational data, SQL queries, read-heavy apps | ✅ **BEST CHOICE** |
| **KV** | Key-Value Store | Session data, config, caching | ❌ No relations |
| **R2** | Blob Storage | Large files, images, media | ❌ Not structured |
| **Durable Objects** | Stateful Compute | Real-time, chat, games | ❌ Overkill |

---

## Recommendation: **Cloudflare D1**

### Why D1?
1. **SQL Queries** - Filter by date, instructor, week
2. **Relational** - Courses → Sections → Assignments
3. **Read Optimized** - Students viewing calendar (mostly reads)
4. **Serverless** - No server management
5. **Free Tier** - 5M reads/day, 100K writes/day, 5GB storage
6. **Works with Pages** - Direct binding to Cloudflare Pages

### D1 Limits (Free Tier)
- 5 million reads/day
- 100,000 writes/day  
- 5GB storage per database
- 10GB max database size

### Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  GitHub Scrape  │────▶│   D1 Database   │◀────│ Cloudflare Page │
│   (Python)      │     │   (SQLite)      │     │   (Frontend)    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
        │                       │                       │
   Extracts data          Stores data            Displays calendar
   from ITP wiki          relationally           to students
```

---

## D1 Database Schema

See: `schema.sql` for the complete database schema.

Tables:
- `courses` - ICM-2025-Code, ICM-2025-Media
- `instructors` - Mimi, Shawn, Ellen, etc.
- `sections` - 01, 02, 03, etc.
- `semesters` - Fall 2025, Spring 2026
- `weeks` - Week 1-16 per semester
- `assignments` - Individual homework items
- `calendar_events` - Flattened view for calendar display

---

## Implementation Steps

1. **Create D1 Database**
   ```bash
   npx wrangler d1 create itp-homework-calendar
   ```

2. **Apply Schema**
   ```bash
   npx wrangler d1 execute itp-homework-calendar --file=./schema.sql
   ```

3. **Create Worker API**
   - GET /api/assignments?week=1&instructor=Mimi
   - GET /api/calendar?month=2025-09
   - POST /api/sync (trigger scrape)

4. **Deploy Frontend**
   - Cloudflare Pages with calendar UI
   - Bind to D1 database

---

## Alternative: Hybrid Approach

For caching hot data:
- **D1** for persistent storage
- **KV** for caching frequently accessed data (e.g., this week's assignments)

```
Request → KV Cache (fast) → D1 Database (if cache miss)
```
