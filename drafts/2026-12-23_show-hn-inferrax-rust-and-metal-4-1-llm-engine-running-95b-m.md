---
generated_at_local: "2026-12-23T15:34:10.445912+00:00"
generated_at_utc: "2026-12-23T15:34:10.445912+00:00"
source: "hackernews"
title: "Show HN: Inferrax – Rust and Metal 4.1 LLM engine running 95B MoE in 23 GiB"
url: "https://github.com/erfanzar/inferrex"
published_at: "2026-12-23T13:43:24+00:00"
score: 86
author: "erfanzar"
typefully_status: "draft_created"
---

# Daily Draft

## Selected Trend
- **Source:** hackernews
- **Title:** Show HN: Inferrax – Rust and Metal 4.1 LLM engine running 95B MoE in 23 GiB
- **URL:** https://github.com/erfanzar/inferrex
- **Published:** 2026-12-23T13:43:24+00:00
- **Score:** 86

## LinkedIn Post (Draft)

What if a 95B LLM could run on a laptop with only 23 GiB of RAM? 🤯 Inferrax shows it’s possible using Rust + Metal and a Mixture‑of‑Experts (MoE) design. The engine is open‑source on GitHub, and it demonstrates how to squeeze huge models into tight memory budgets by routing tokens through a subset of experts. For aspiring Data/AI engineers, the key takeaway is: if you’re building inference pipelines on commodity GPUs, consider Rust for low‑level speed and Metal for efficient GPU dispatch. Plus, MoE lets you scale parameters without proportional memory growth. This means you can prototype large models locally before scaling out to the cloud. How would you leverage Rust/Metal for your next inference project? #LLM #Rust #DataEngineering #AIEngineering https://github.com/erfanzar/inferrex

## Technical Article Outline

# Inferrax: Running a 95B Mixture‑of‑Experts LLM on 23 GiB with Rust and Metal

**Target audience**: Data/AI engineers, ML practitioners, and Master 1 SIIA students learning inference engineering.

**Estimated reading time**: 15–20 minutes

**Learning goals**
- Understand how MoE scales parameter count while keeping memory usage low.
- Learn why Rust + Metal is a powerful combination for inference.
- Gain hands‑on experience setting up, optimizing, and deploying a large LLM on modest hardware.
- Identify common pitfalls in MoE inference pipelines.

## 1. Introduction
- Why 95B parameters are interesting for research and product.
- The challenge of running such models on consumer GPUs.
- Overview of Inferrax and its novelty.

## 2. Background
- Quick refresher on Mixture‑of‑Experts (MoE) architecture.
- Basics of Rust: safety, performance, and FFI.
- Metal API: GPU acceleration on macOS and iOS.

## 3. Environment Setup
- Installing Rust toolchain and Cargo.
- Configuring Metal: driver checks, GPU selection.
- Dependencies: tch‑rust, ndarray, and other crates.

## 4. Loading the Inferrax Model
- Downloading the 95B checkpoint.
- Loading weights with Rust bindings.
- Inspecting the MoE gating mechanism.

## 5. Optimizing Inference
- Batch sizing strategies for memory‑constrained GPUs.
- Memory pooling and reuse.
- Dispatching work to Metal compute shaders.
- Profiling latency vs throughput.

## 6. Performance Evaluation
- Baseline metrics on a 23 GiB machine.
- Comparing with CPU‑only and other frameworks.
- Visualizing memory usage over time.

## 7. Deployment Scenarios
- Edge devices: mobile, embedded GPUs.
- Cloud: scaling with multiple GPUs.
- Hybrid: on‑prem inference with remote fine‑tuning.

## 8. Extending the Engine
- Adding custom layers or adapters.
- Fine‑tuning a subset of experts.
- Integrating with data pipelines (Kafka, Spark).

## Mini‑Project Idea
Build a simple HTTP server in Rust that loads Inferrax and serves inference requests. Deploy it locally and benchmark latency for different prompt lengths.

## Pitfalls & Common Mistakes
- Forgetting to enable Metal Performance Shaders → slower kernels.
- Mis‑estimating batch size → out‑of‑memory crashes.
- Ignoring the gating distribution → uneven expert load.
- Overlooking GPU memory fragmentation.

## What I’ll Learn Next
- Quantization techniques for MoE.
- Pipeline parallelism across multiple GPUs.
- Integrating inference into a full data engineering pipeline (ETL, streaming).
- Security and privacy considerations for large‑model deployments.

## Typefully
- Status: draft_created
- Response: `{"id": 12920321, "social_set_id": 383437, "draft_id": 12920321, "status": "draft", "publish_state": null, "created_at": "2026-12-23T15:34:10.350Z", "updated_at": "2026-12-23T15:34:10.349Z", "scheduled_date": null, "published_at": null, "draft_title": "[Draft] Show HN: Inferrax – Rust and Metal 4.1 LLM engine running 95B MoE in 23 GiB", "tags": [], "preview": "What if a 95B LLM could run on a laptop with only 23 GiB of RAM? 🤯 Inferrax shows it’s possible...", "share_url": null, "private_url": "https://typefully.com/?d=12920321&a=383437", "platforms": {"x": {"enabled": false}, "linkedin": {"enabled": true, "posts": [{"text": "What if a 95B LLM could run on a laptop with only 23 GiB of RAM? 🤯 Inferrax shows it’s possible using Rust + Metal and a Mixture‑of‑Experts (MoE) design. The engine is open‑source on GitHub, and it demonstrates how to squeeze huge models into tight memory budgets by routing tokens through a subset of experts. For aspiring Data/AI engineers, the key takeaway is: if you’re building inference pipelines on commodity GPUs, consider Rust for low‑level speed and Metal for efficient GPU dispatch. Plus, MoE lets you scale parameters without proportional memory growth. This means you can prototype large models locally before scaling out to the cloud. How would you leverage Rust/Metal for your next inference project? #LLM #Rust #DataEngineering #AIEngineering https://github.com/erfanzar/inferrex", "media_ids": [], "linkedin_reshare_urn": null, "hide_link_preview": false}], "settings": null}, "mastodon": {"enabled": false}, "threads": {"enabled": false}, "bluesky": {"enabled": false}, "substack": {"enabled": false}, "x_article": null}, "x_published_url": null, "linkedin_published_url": null, "mastodon_published_url": null, "threads_published_url": null, "bluesky_published_url": null, "substack_published_url": null, "x_article_published_url": null, "x_post_published_at": null, "linkedin_post_published_at": null, "mastodon_post_published_at": null, "threads_post_published_at": null, "bluesky_post_published_at": null, "substack_post_published_at": null, "x_article_published_at": null, "scratchpad_text": null, "parent_draft_id": null, "parent_social_set_id": null, "parent_offset_seconds": null, "engagement_kind": null, "follows_parent": false}`
