<a href="https://elmohamad.dev">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
    <img src="assets/banner-light.png" alt="Mohamad Liyaghi, backend and AI engineer: still shipping every week. Software engineer at Zebracat. elmohamad.dev">
  </picture>
</a>

<samp>[elmohamad.dev](https://elmohamad.dev) · [résumé](https://elmohamad.dev/cv.html) · [medium](https://medium.com/@el_mohamad) · [linkedin](https://www.linkedin.com/in/mohamad-liyaghi/) · [telegram](https://t.me/El_mohamad) · [liaghimohamad69@gmail.com](mailto:liaghimohamad69@gmail.com)</samp>

I'm a software engineer at **[Zebracat](https://www.zebracat.ai)**, an AI video generation product. I build its backend and AI features, and the frontend when a feature needs both.

I've written Python for five years, mostly Django and FastAPI services with background jobs, search, and enough tracing to find out why something broke. Some Go too. Most Saturdays I publish an article about building with LLMs.

<samp>Python · Go · Django · FastAPI · Celery · PostgreSQL · Redis · Elasticsearch · LLM APIs · RAG · TypeScript · React · Docker · Kubernetes</samp>

## Open source

- **[FoodAnywhere](https://github.com/mohamad-liyaghi/FoodAnywhere)** · ★ 40<br>Find restaurants nearby and follow an order through the kitchen. PostGIS does the search, Celery the slow work, and OpenTelemetry traces each request into the job that finishes it.

- **[fast-commerce](https://github.com/mohamad-liyaghi/fast-commerce)** · ★ 22<br>A store API on FastAPI. Background jobs stay off the request path, and the test suite runs in CI before a deploy.

- **[AcademyMaster](https://github.com/mohamad-liyaghi/AcademyMaster)** · ★ 21<br>An academy's courses, teachers and enrolments in one Django API, with separate access for admins, managers, teachers and students. Celery runs the scheduled jobs.

- **[FastQuora](https://github.com/mohamad-liyaghi/FastQuora)** · ★ 11<br>Questions and answers on FastAPI, with Elasticsearch for search, Redis for cache, and tracing through both.

- **[web-orchestrator](https://github.com/mohamad-liyaghi/web-orchestrator)** · [play it in the browser](https://elmohamad.dev/web-orchestrator/)<br>Play an orchestra with your hands and your mouth. Hand tracking, face tracking and the audio engine run on your device, and no video or sound leaves it.

## Open source at work

Zebracat's developer tools are public, and I maintain them.

- **[zebracat-cli](https://github.com/zebracatai/zebracat-cli)**<br>Make, edit, translate and publish videos from a terminal. Go.
- **[zebracat-python](https://github.com/zebracatai/zebracat-python)** and **[zebracat-node](https://github.com/zebracatai/zebracat-node)**<br>The official SDKs, on PyPI and npm.
- **[skills](https://github.com/zebracatai/skills)**<br>Agent skills and MCP setup for Claude Code, Cursor, Codex and Gemini CLI.

## Writing

Notes on shipping LLM features that hold up outside a demo.

<!-- MEDIUM:START -->
- [Stop Counting Training Examples](https://medium.com/@el_mohamad/stop-counting-training-examples-2341b33a56fd) · Dec 5, 2026
- [Stop Fine-Tuning LLMs Before You Know What Failed](https://medium.com/@el_mohamad/stop-fine-tuning-llms-before-you-know-what-failed-6e3a1eddb2f0) · Nov 28, 2026
- [Stop Treating RAG and AI Agents Like Magic](https://medium.com/@el_mohamad/stop-treating-rag-and-ai-agents-like-magic-0882a234d209) · Nov 21, 2026
- [Stop Treating Prompt Engineering Like Guesswork](https://medium.com/@el_mohamad/stop-treating-prompt-engineering-like-guesswork-777c617782c9) · Nov 14, 2026
- [Stop Choosing LLMs by Leaderboard Scores](https://medium.com/@el_mohamad/stop-choosing-llms-by-leaderboard-scores-136ffd1dffec) · Nov 7, 2026
<!-- MEDIUM:END -->

All of it at **[medium.com/@el_mohamad](https://medium.com/@el_mohamad)**.
