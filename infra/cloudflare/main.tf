# Cloudflare DNS for loriendream.com. Token: CLOUDFLARE_API_TOKEN (infra/.env, Zone:DNS:Edit).
# Records stay DNS only (proxied = false) so Fly terminates TLS.

terraform {
  required_providers {
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "~> 5.0"
    }
  }
}

provider "cloudflare" {}

data "cloudflare_zone" "ld" {
  filter = { name = "loriendream.com" }
}

locals {
  zone_id = data.cloudflare_zone.ld.zone_id
  fly_v4  = "66.241.124.22"           # fly ips list -a loriendream (shared)
  fly_v6  = "2a09:8280:1::257:f18:0"  # dedicated
}

resource "cloudflare_dns_record" "apex_a" {
  zone_id = local.zone_id
  name    = "loriendream.com"
  type    = "A"
  content = local.fly_v4
  ttl     = 1 # auto
  proxied = false
}

resource "cloudflare_dns_record" "apex_aaaa" {
  zone_id = local.zone_id
  name    = "loriendream.com"
  type    = "AAAA"
  content = local.fly_v6
  ttl     = 1
  proxied = false
}

resource "cloudflare_dns_record" "www" {
  zone_id = local.zone_id
  name    = "www.loriendream.com"
  type    = "CNAME"
  content = "loriendream.fly.dev"
  ttl     = 1
  proxied = false
}
