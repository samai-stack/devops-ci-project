variable "docker_host" {
  description = "Адрес Docker Engine"
  type        = string
  default     = "unix:///var/run/docker.sock"
}

variable "environment" {
  description = "Имя окружения — префикс имён контейнеров, сети и томов"
  type        = string
  default     = "staging"
}

variable "app_image" {
  description = "Docker-образ приложения (например, ghcr.io/<owner>/<repo>:sha-abc1234)"
  type        = string
  default     = "ghcr.io/samai-stack/devops-ci-project:latest"
}

variable "pull_app_image" {
  description = "Скачивать образ приложения из реестра (false — использовать локально собранный)"
  type        = bool
  default     = true
}

variable "bind_ip" {
  description = "IP, на котором публикуются порты (127.0.0.1 — доступ только с этого компьютера)"
  type        = string
  default     = "127.0.0.1"
}

variable "ports" {
  description = "Внешние порты сервисов (отличаются от docker-compose, чтобы окружения не конфликтовали)"
  type = object({
    app        = number
    prometheus = number
    grafana    = number
  })
  default = {
    app        = 5001
    prometheus = 9091
    grafana    = 3001
  }
}

variable "grafana_admin_password" {
  description = "Пароль администратора Grafana"
  type        = string
  default     = "admin"
  sensitive   = true
}
