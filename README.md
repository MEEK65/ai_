# AI Social Media Agent & Reels Automation Dashboard

A full-stack Next.js application for autonomous social media management with competitor research, AI-powered Reel generation, human-in-the-loop approval workflows, and multi-platform publishing.

## Tech Stack

- **Frontend**: Next.js 15 (App Router), TypeScript, Tailwind CSS
- **Database**: SQLite via Prisma ORM
- **UI Components**: Radix UI primitives + custom components

## Prerequisites

Before running this application, ensure you have:

1. **Node.js** (v18.17+ or v20+)
2. **npm** or **yarn**

## Setup

### 1. Install Dependencies

```bash
npm install
# or
yarn install
```

### 2. Configure Environment Variables

Copy the example environment file and update with your API keys:

```bash
cp .env.example .env
```

Edit `.env` with your actual API keys:

```env
# Database
DATABASE_URL="file:./dev.db"

# AI API Keys (Required)
OPENAI_API_KEY="your-openai-api-key"
ANTHROPIC_API_KEY="your-anthropic-api-key"
ELEVENLABS_API_KEY="your-elevenlabs-api-key"
GOOGLE_API_KEY="your-gemini-api-key"
VIDEO_API_KEY="your-video-generation-api-key"

# Social Media API Keys (for publishing)
INSTAGRAM_ACCESS_TOKEN="your-instagram-token"
INSTAGRAM_REFRESH_TOKEN="your-instagram-refresh-token"
YOUTUBE_API_KEY="your-youtube-api-key"
FACEBOOK_PAGE_TOKEN="your-facebook-page-token"
LINKEDIN_ACCESS_TOKEN="your-linkedin-token"
TWITTER_BEARER_TOKEN="your-twitter-bearer-token"
```

### 3. Initialize the Database

Generate Prisma client and run migration:

```bash
npx prisma generate
npx prisma migrate dev --name init
```

### 4. Seed the Database

Add sample data for testing:

```bash
npx prisma db seed
```

### 5. Start the Development Server

```bash
npm run dev
# or
yarn dev
```

The application will be available at `http://localhost:3000`.

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build production bundle
- `npm run start` - Start production server
- `npm run lint` - Run ESLint
- `npx prisma studio` - Open Prisma Studio (database GUI)

## Project Structure

```
social-media-ai-platform/
├── prisma/
│   ├── schema.prisma      # Database schema
│   └── seed.ts            # Seed data script
├── src/
│   ├── app/
│   │   ├── page.tsx           # Main Dashboard
│   │   ├── competitors/       # Competitor Research Module
│   │   ├── reel-studio/       # Reel Studio & AI Generation
│   │   ├── approval-queue/    # Approval Queue (Human-in-the-loop)
│   │   ├── integrations/      # Social Media Connections
│   │   └── settings/          # Brand Voice & Settings
│   ├── components/
│   │   ├── dashboard-layout.tsx   # Sidebar navigation
│   │   ├── activity-log.tsx       # Live agent activity
│   │   ├── agent-control.tsx      # Agent pause/resume
│   │   ├── stat-card.tsx          # Stats cards
│   │   └── ui/                    # UI components
│   └── lib/
│       └── db.ts            # Prisma client singleton
├── tailwind.config.js
├── tsconfig.json
└── next.config.js
```

## Available API Integrations

| Platform    | Service          | Purpose                    |
|-------------|------------------|----------------------------|
| Instagram   | Graph API        | Reels & Stories posting    |
| YouTube     | YouTube Data API | Shorts uploading           |
| Facebook    | Graph API        | Reels & Feed posting       |
| LinkedIn    | Marketing API    | Native Reels support       |
| X/Twitter   | v2 API           | Thread/Tweet automation    |
| OpenAI      | GPT-4            | Content generation         |
| Anthropic   | Claude 3.5       | Strategy & analysis        |
| ElevenLabs  | Voice API        | AI voice overs             |
| Gemini      | Image API        | Thumbnail generation       |

## Reel Workflow

1. **Research** - AI analyzes competitor content
2. **Generate** - AI creates hooks, scripts, captions
3. **Preview** - Video preview with text overlay
4. **Approve** - Human review before scheduling
5. **Publish** - Auto-publish to connected accounts

## License

MIT