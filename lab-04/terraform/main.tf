terraform {
  required_version = ">= 1.6.0"
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

provider "docker" {
  host = var.docker_host
}

resource "random_password" "db" {
  length  = 24
  special = false
}

resource "docker_network" "lab" {
  name = "lab04"
}

resource "docker_volume" "pgdata" {
  name = "lab04-pgdata"
}

resource "docker_image" "postgres" {
  name         = "postgres:16-alpine"
  keep_locally = true
}

resource "docker_image" "nginx" {
  name         = "nginx:1.27-alpine"
  keep_locally = true
}

# ---------- database: no ports block ----------
resource "docker_container" "db" {
  name  = "lab04-db"
  image = docker_image.postgres.image_id
  env = [
    "POSTGRES_USER=catshop",
    "POSTGRES_DB=catshop",
    "POSTGRES_PASSWORD=${random_password.db.result}",
  ]
  networks_advanced {
    name    = docker_network.lab.name
    aliases = ["db"]
  }
  volumes {
    volume_name    = docker_volume.pgdata.name
    container_path = "/var/lib/postgresql/data"
  }
}

# ---------- web copies: ONE resource with count ----------
resource "docker_container" "web" {
  count    = var.web_count
  name     = "lab04-web-${count.index}"
  hostname = "web-${count.index}"
  image    = docker_image.nginx.image_id

  networks_advanced {
    name = docker_network.lab.name
  }

  upload {
    file    = "/etc/nginx/conf.d/default.conf"
    content = <<-EOT
      server {
        listen 80;
        default_type text/plain;
        location = /health { return 200 "ok\n"; }
        location = /whoami { return 200 "$hostname\n"; }
      }
    EOT
  }
}

# ---------- proxy: the only container with ports ----------
resource "docker_container" "proxy" {
  name  = "lab04-proxy"
  
  image = docker_image.nginx.image_id

  networks_advanced {
    name = docker_network.lab.name
  }

  ports {
    internal = 80
    external = var.port
    ip       = var.bind_ip
  }

  upload {
    file = "/etc/nginx/conf.d/default.conf"
    content = templatefile("${path.module}/nginx.conf.tftpl", {
      web_names = [for c in docker_container.web : c.name]
    })
  }
}