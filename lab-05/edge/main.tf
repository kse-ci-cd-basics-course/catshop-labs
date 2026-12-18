terraform {
  required_version = ">= 1.6.0"

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {
  host = var.docker_host
}

locals {
  edge_network_name = "lab05-edge"
}

resource "docker_network" "edge" {
  name = local.edge_network_name
}

resource "docker_image" "nginx" {
  name         = "nginx:1.27-alpine"
  keep_locally = true
}

resource "docker_container" "edge" {
  name  = "lab05-edge-proxy"
  image = docker_image.nginx.image_id

  ports {
    internal = 80
    external = var.port
    ip        = var.bind_ip
  }

  networks_advanced {
    name = docker_network.edge.name
  }

  upload {
    file = "/etc/nginx/conf.d/default.conf"

    content = templatefile("${path.module}/nginx.conf.tftpl", {
      integration_proxy = "lab05-integration-proxy"
      prod_proxy        = "lab05-prod-proxy"
    })
  }

  depends_on = [
    docker_network.edge,
  ]
}