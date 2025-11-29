# Homework Pipeline Console

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      WEB CONSOLE                                 │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │Dashboard │ │ Sources  │ │ Calendar │ │ Settings │           │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   NORMALIZATION LAYER                            │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │              Unified Assignment Schema                   │    │
│  │  { id, title, due_date, course, instructor, source }   │    │
│  └─────────────────────────────────────────────────────────┘    │
│                              │                                   │
│     ┌────────────────────────┼────────────────────────┐         │
│     ▼                        ▼                        ▼         │
│  ┌──────────┐          ┌──────────┐          ┌──────────┐       │
│  │  GitHub  │          │Brightspace│         │  Manual  │       │
│  │  Adapter │          │  Adapter │          │  Entry   │       │
│  └──────────┘          └──────────┘          └──────────┘       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    DATA SOURCES                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐        │
│  │  GitHub  │  │Brightspace│  │  Canvas  │  │   API    │        │
│  │  ITP     │  │   NYU    │  │  (other) │  │  Custom  │        │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘        │
└─────────────────────────────────────────────────────────────────┘
```

## Features

- **Dashboard**: Overview of all assignments, upcoming deadlines
- **Sources**: Configure and manage data sources (GitHub, Brightspace, etc.)
- **Pipeline**: Run scrapes, view logs, manage sync schedules
- **Calendar**: View assignments in calendar format
- **Normalization**: Unified schema across all sources

## Tech Stack

- **Frontend**: HTML + Alpine.js + Tailwind CSS
- **Backend**: Python (local) / Cloudflare Workers (production)
- **Database**: SQLite (local) / Cloudflare D1 (production)
- **AI**: OpenAI / Cloudflare Workers AI for parsing
