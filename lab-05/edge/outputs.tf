output "edge_container_name" {
  description = "Name of the edge proxy container"
  value       = docker_container.edge.name
}

output "edge_network_name" {
  description = "Name of the shared edge network"
  value       = docker_network.edge.name
}

output "edge_url" {
  description = "Local URL of the edge proxy"
  value       = "http://${var.bind_ip}:${var.port}"
}