# Architecture 4: Nuxt slices Architecture with Vertical Slices

## Overview
A vertical slices-based architecture where the core system is a base slice providing essential services (authentication, routing, shared components) while each Living Block is implemented as a separate slice containing its own pages, components, composables, and API routes. This architecture leverages a slice composition system to enable teams to work independently on complete full-stack features while maintaining type safety and shared infrastructure.

## Key Characteristics
- **Base slice**: Core slice provides shared infrastructure and configuration
- **Living Block slices**: Each block is a complete slice with pages/, components/, server/api/, composables/
- **Auto-imports**: Type-safe imports across slices with zero configuration
- **Unified Build**: Single build process combines all slices seamlessly
- **Full-Stack TypeScript**: End-to-end type safety from frontend to API routes
- **File-based Routing**: Each slice contributes routes automatically

## Benefits
- Complete team ownership of full-stack features
- Type-safe development with auto-imports and IntelliSense
- Hot module replacement across all slices during development
- Unified SSR/SSG configuration with per-route flexibility
- Vue 3 Composition API for reactive, composable logic
- Shared state management through Pinia stores
- Automatic code splitting and optimization

## Trade-offs
- slice composition complexity can be challenging to debug
- Build time increases with number of slices
- Potential conflicts in route definitions between slices

## System Diagram

```
┌──────────────────────────────────────────────────────────────┐
│                    Slice Application                         │
│                  (Unified Build & Routing)                   │
└─────────┬────────────┬────────────┬────────────┬─────────────┘
          │            │            │            │
┌─────────▼──────┐ ┌───▼─────┐ ┌────▼────┐ ┌─────▼───┐
│ Living Block   │ │ Living  │ │ Living  │ │ Living  │
│    slice 1     │ │ Block   │ │ Block   │ │ Block   │
│                │ │ slice 2 │ │ slice 3 │ │ slice N │
│ ┌────────────┐ │ │┌───────┐│ │┌───────┐│ │┌───────┐│
│ │pages/      │ │ ││pages/ ││ ││pages/ ││ ││pages/ ││
│ │components/ │ │ ││comp./ ││ ││comp./ ││ ││comp./ ││
│ │composables/│ │ ││compos.││ ││compos.││ ││compos.││
│ │server/api/ │ │ ││api/   ││ ││api/   ││ ││api/   ││
│ │plugins/    │ │ ││plugin.││ ││plugin.││ ││plugin.││
│ └────────────┘ │ │└───────┘│ │└───────┘│ │└───────┘│
└─────────┬──────┘ └────┬────┘ └────┬────┘ └────┬────┘
          │             │           │           │
┌─────────▼─────────────▼───────────▼───────────▼─────────┐
│                     Base slice                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │        Shared Components & Layouts               │   │
│  └──────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────┐   │
│  │     Authentication & Security Middleware         │   │
│  └──────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────┐   │
│  │          Pinia Stores & Global State             │   │
│  └──────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────┐   │
│  │         Shared Composables & Utils               │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────┬───────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────┐
│                   Web Server                            │
│  ┌──────────────────────────────────────────────────┐   │
│  │    Unified API Routes from All slices            │   │
│  └──────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────┐   │
│  │      SSR/SSG Engine & Data Fetching              │   │
│  └──────────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────────┐   │
│  │    Database & External Service Integrations      │   │
│  │           (PostgreSQL + LLM API Gateway)        │   │
│  └──────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

## External Dependencies
- **LLM API Gateway**: Integrated API routes for connecting to multiple AI services (OpenAI, Anthropic, Azure OpenAI) with type-safe composables
- **Third-party APIs**: RESTful integrations accessible through server/api/ routes in each slice
- **External Services**: Social media APIs, analytics services, payment processors integrated through composables and server middleware

## Use Case Fit
Perfect for teams building complex agency workflows where different departments need full-stack ownership. Ideal for organizations wanting type-safe development with rapid prototyping capabilities. Excellent when teams need shared design systems but independent feature development. Great for agencies requiring SEO-optimized pages with dynamic, interactive components for campaign management and client collaboration.