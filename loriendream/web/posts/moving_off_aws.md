---
title: Moving Lorien Dream off AWS
date: 2026-12-20
summary: How to host your project for about $1 a month on modern infra you control.
draft: false        # optional; hides the post
---
I have used AWS heavily since 2020 (Bazaarvoice, Distrokid and TrendAI). I've earned their Solutions Architect Associate cert. I've even gone so far as to host my portfolio using their services. It's a great way to learn how to safely deploy a public application end-to-end, but if you're looking to host an app long-term, there are better options.

Hosting this portfolio on AWS cost me ~$40 per month. I moved the entire backend to Fly.io, Neon Postgres and Cloudflare for under $1 per month -- the only expense is your domain renewal! &#x1F60E;



| Service | AWS | $/mo | Fly.io + Neon + Cloudflare | $/mo |
|---|---|---|---|---|
| Public IPv4 addresses | 3 IPs (ALB in 2 AZs + EC2) | $11.16 | Fly shared IP | $0 |
| Load balancer + TLS | ALB + ACM | $16.76 | Fly edge | $0 |
| Compute | EC2 t2.micro | $8.63 | Fly machine (auto-stop) | ~$1.00 |
| Disk / database | EBS (EC2-Other) | $0.64 | Neon free plan | $0 |
| Secrets | Secrets Manager | $0.80 | Fly secrets | $0 |
| DNS | Route 53 | $0.50 | Cloudflare DNS | $0 |
| Domain (.com) | Route 53 (~$15/yr) | $1.25 | Cloudflare (~$10.50/yr) | $0.88 |
| Other | S3, CloudTrail, misc | $0.01 | | $0 |
| **Total** | | **$39.75** | | **~$1.88** |
| **Billed** | | **$39.75** | | **$0.88** (Fly waives monthly invoices < $5) |


Fly.io lets you deploy infra via their CLI from a toml file, programmatically add secrets, run your app from a Docker image, issue TLS certificates, etc. Neon gives you a Postgres database that scales down completely when not in use. And Cloudflare gives you a top-tier DNS:

**Before (AWS)**

```text
Route 53 (DNS)
   │
   ▼
Application Load Balancer + ACM (TLS)
   │
   ▼
EC2 t2.micro ── Docker Compose
   ├── Nginx (reverse proxy, static files)
   ├── Django + gunicorn
   └── Postgres (container, EBS disk)

Secrets Manager → env vars at boot · CloudFormation + bash deploy scripts
```

**After (Fly.io + Neon + Cloudflare)**

```text
Cloudflare (DNS only)
   │
   ▼
Fly edge (TLS, routing)
   │
   ▼
Fly machine ── Django + gunicorn + WhiteNoise (auto-stops when idle)
   │
   ▼
Neon Postgres (scales to zero)

fly secrets · fly.toml + OpenTofu · GitHub Actions deploys on merge
```

The migration was essentially:

 - Drop the Nginx container and serve static files with WhiteNoise middleware
 - Remove the Cloudformation templates and incorporate a fly.toml file
 - Add fly secrets from a .env file
 - Run the ETL to populate the database
 - Cut over the DNS to Cloudflare

Since the infra scales down completely, cold starts are a thing, but usually last no more than a second or two.

With AI, and welcomed interruptions from my toddler, I was able to get the backend moved, the domain transfer initiated and some basic CI/CD set up with GitHub Actions in about 7 hours.