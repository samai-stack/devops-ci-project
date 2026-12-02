terraform {
  required_version = ">= 1.6"

  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.6"
    }
  }
}

# Подключение к Docker. По умолчанию — Linux-сокет (GitHub Actions, Linux-сервер).
# На Windows с Docker Desktop: -var 'docker_host=npipe:////./pipe/dockerDesktopLinuxEngine'
provider "docker" {
  host = var.docker_host
}
