terraform {
  required_version = ">= 1.6.0"

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

locals {
  prefix = "lab05-${var.environment}"
}

resource "docker_network" "app" {
  name = "${local.prefix}-app"
}

resource "docker_volume" "postgres" {
  name = "${local.prefix}-pgdata"
}

resource "docker_image" "postgres" {
  name         = "postgres:16-alpine"
  keep_locally = true
}

resource "docker_image" "nginx" {
  name         = "nginx:1.27-alpine"
  keep_locally = true
}

resource "docker_image" "app" {
  name         = var.image
  keep_locally = true
}

resource "docker_container" "db" {
  name  = "${local.prefix}-db"
  image = docker_image.postgres.image_id

  env = [
    "POSTGRES_USER=catshop",
    "POSTGRES_DB=catshop",
    "POSTGRES_PASSWORD=${var.db_password}",
  ]

  networks_advanced {
    name    = docker_network.app.name
    aliases = ["db"]
  }

  volumes {
    volume_name    = docker_volume.postgres.name
    container_path = "/var/lib/postgresql/data"
  }
}

resource "docker_container" "app" {
  count = 2

  name  = "${local.prefix}-app-${count.index}"
  image = docker_image.app.image_id

  env = [
    "APP_ENV=${var.environment}",
    "LOG_LEVEL=${var.log_level}",
    "CAT_GREETING=${var.cat_greeting}",
    "CATS_PER_PAGE=${var.cats_per_page}",
    "APP_SECRET=${var.app_secret}",
    "DATABASE_URL=postgresql://catshop:${urlencode(var.db_password)}@db:5432/catshop",
    "GIT_SHA=${var.git_sha}",
    "IMAGE_DIGEST=${var.image_digest}",
    "INSTANCE_ID=${local.prefix}-app-${count.index}",
    "PORT=8080",
    "DB_RETRIES=30",
  ]

  networks_advanced {
    name = docker_network.app.name
  }
}

resource "docker_container" "proxy" {
  name  = "${local.prefix}-proxy"
  image = docker_image.nginx.image_id

  networks_advanced {
    name = docker_network.app.name
  }

  networks_advanced {
    name = var.edge_network_name
  }

  upload {
    file = "/etc/nginx/conf.d/default.conf"

    content = templatefile("${path.module}/nginx.conf.tftpl", {
      app_names = [for c in docker_container.app : c.name]
    })
  }

  depends_on = [
    docker_container.db,
    docker_container.app,
  ]
}