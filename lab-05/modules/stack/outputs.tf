output "proxy_name" {
  description = "Name of the environment proxy"
  value       = docker_container.proxy.name
}

output "app_names" {
  description = "Names of the two application containers"
  value       = [for c in docker_container.app : c.name]
}

output "database_name" {
  description = "Name of the environment database"
  value       = docker_container.db.name
}
