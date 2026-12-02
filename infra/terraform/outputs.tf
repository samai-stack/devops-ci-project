output "app_url" {
  description = "Адрес приложения"
  value       = "http://${var.bind_ip}:${var.ports.app}"
}

output "prometheus_url" {
  description = "Адрес Prometheus"
  value       = "http://${var.bind_ip}:${var.ports.prometheus}"
}

output "grafana_url" {
  description = "Адрес дашборда Grafana"
  value       = "http://${var.bind_ip}:${var.ports.grafana}/d/taskmanager"
}
