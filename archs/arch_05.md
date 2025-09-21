# Architecture 5: Serverless Edge Functions (Supabase)

## Overview
A modern edge-first architecture leveraging Supabase Edge Functions where Living Blocks run as Deno-based edge functions distributed globally. This architecture provides low-latency execution close to users, with Supabase handling authentication, real-time subscriptions, and PostgreSQL storage. Blocks communicate through database events and real-time channels, perfect for collaborative workflows with global teams.

## Key Characteristics
- **Global Edge Distribution**: Functions run close to users worldwide
- **Deno Runtime**: Modern JavaScript/TypeScript execution environment
- **Real-time Collaboration**: Built-in WebSocket support for live updates
- **PostgreSQL + Vector**: Full SQL database with AI/ML capabilities
- **Integrated Auth**: Built-in user authentication and row-level security

## Benefits
- Ultra-low latency for global users
- Real-time collaboration out of the box
- Modern TypeScript/JavaScript development experience
- Integrated full-stack platform reduces complexity
- Cost-effective with generous free tiers

## Trade-offs
- Younger ecosystem compared to AWS/Azure
- Limited to Deno runtime (no Python/Java blocks)
- Less enterprise-grade features than major cloud providers
- Vendor lock-in to Supabase platform

## System Diagram

```
┌──────────────────────────────────────────────────────────┐
│                   Global CDN Edge Network                │
│                    (Multiple Regions)                    │
└───────┬────────────┬────────────┬────────────┬───────────┘
        │            │            │            │
┌───────▼─────┐ ┌────▼─────┐ ┌────▼─────┐ ┌────▼─────┐
│   Edge      │ │  Edge    │ │  Edge    │ │  Edge    │
│  Location   │ │ Location │ │ Location │ │ Location │
│    US       │ │    EU    │ │   APAC   │ │   LATAM  │
└──────┬──────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘
       │             │            │            │
┌──────▼─────────────▼────────────▼────────────▼─────────┐
│              Supabase Edge Functions Layer             │
│  ┌─────────────────────────────────────────────────┐   │
│  │    Living Block Edge Functions (Deno Runtime)   │   │
│  │  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐   │   │
│  │  │Block1│ │Block2│ │Block3│ │Block4│ │BlockN│   │   │
│  │  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘   │   │
│  └─────────────────────────────────────────────────┘   │
└────────────────────────┬───────────────────────────────┘
                         │
┌────────────────────────▼───────────────────────────────┐
│                 Supabase Platform                      │
│  ┌──────────────────────────────────────────────────┐  │
│  │            Realtime Subscriptions                │  │
│  │         (WebSocket Connections/Channels)         │  │
│  └──────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────┐  │
│  │              PostgreSQL Database                 │  │
│  │   ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐    │  │
│  │   │Blocks  │ │Workflow│ │ Users  │ │ State  │    │  │
│  │   │ Table  │ │ Table  │ │ Table  │ │ Table  │    │  │
│  │   └────────┘ └────────┘ └────────┘ └────────┘    │  │
│  └──────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Auth (JWT) | Storage | Vector | LLM Endpoints   │  │
│  └──────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────┘
```

## External Dependencies
- **LLM API Services**: Direct integration with AI APIs through edge functions (OpenAI, Anthropic, Replicate for open-source models)
- **Real-time APIs**: WebSocket connections to external services for live data feeds (social media, news, analytics)
- **Third-party Integrations**: External APIs accessible from edge functions with global caching

## Use Case Fit
Perfect for global agencies with distributed teams needing real-time collaboration. Ideal for agencies prioritizing developer experience and rapid prototyping. Excellent for campaigns requiring low-latency user interactions (social media monitoring, live event responses) and when teams prefer modern JavaScript/TypeScript development.