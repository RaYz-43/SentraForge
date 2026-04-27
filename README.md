# SentraForge Security Platform

SentraForge is a student-built AI-assisted purple-team security simulation platform. It combines adaptive red-team and blue-team workflows with a live dashboard, policy-gated response, and learning-driven session tracking.

## What it does

- Simulates adaptive attack and defense cycles
- Tracks session outcomes, learning notes, and approvals
- Presents live security activity in a dashboard
- Uses local LLMs for attack generation and defensive reasoning

## Tech stack

- Backend: FastAPI, Python, SQLAlchemy
- Frontend: Next.js, React, Tailwind CSS
- AI: Ollama with Llama 3 and Qwen 2.5
- Storage: PostgreSQL, Redis

## Project structure

- `backend/` — API, orchestration, repositories, and services
- `frontend/` — dashboard UI and client-side views

## Getting started

1. Configure environment variables using `.env.example`
2. Start PostgreSQL and Redis
3. Run the backend and frontend apps
4. Open the dashboard and launch a simulation

## Notes

This project is intended as a learning and portfolio project focused on security simulation, AI orchestration, and dashboarding.
