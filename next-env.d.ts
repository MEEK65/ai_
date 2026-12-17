/// <reference types="next" />
/// <reference types="next/types/global" />
/// <reference types="next/image-types/global" />

declare namespace NodeJS {
  interface ProcessEnv {
    NEXT_PUBLIC_API_URL?: string
    DATABASE_URL?: string
    OPENAI_API_KEY?: string
    ANTHROPIC_API_KEY?: string
    ELEVENLABS_API_KEY?: string
    GOOGLE_API_KEY?: string
    VIDEO_API_KEY?: string
    INSTAGRAM_ACCESS_TOKEN?: string
    INSTAGRAM_REFRESH_TOKEN?: string
    YOUTUBE_API_KEY?: string
    FACEBOOK_PAGE_TOKEN?: string
    LINKEDIN_ACCESS_TOKEN?: string
    TWITTER_BEARER_TOKEN?: string
  }
}