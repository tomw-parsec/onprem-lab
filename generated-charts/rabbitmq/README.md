# RabbitMQ Helm Chart

Deploys a RabbitMQ cluster with automated configuration and testing capabilities.

## Quick Start

```bash
# Install chart
helm install my-rabbitmq ./rabbitmq

# Test deployment
make test-queue

# Access management UI
kubectl port-forward service/[cluster-name] 15672:15672
```

## Prerequisites

- RabbitMQ Cluster Operator
- RabbitMQ Messaging Topology Operator
- Helm 3.x
- `kubectl` for Kubernetes access

## Configuration

Configure via `values.yaml`:

```yaml
cluster:
  name: "my-rabbit"
  spec:
    replicas: 3
    # Custom RabbitMQ image (optional)
    image: "registry.example.com/rabbitmq:3.12.10"
    persistence:
      storage: "20Gi"

queues:
  - name: "my-queue"
    spec:
      name: "orders"
      durable: true

users:
  - name: "app-user"
    spec:
      tags: ["policymaker"]
```

## Testing

```bash
make test-queue          # Test messaging
make test-users          # Test authentication  
make deploy-test-pod     # Deploy test client
make list-resources      # Show all resources
make help               # Show all commands
```

## Essential Commands

```bash
make test-queue          # Test messaging functionality
make test-users          # Test authentication
make deploy-test-pod     # Deploy test client
make list-resources      # Show all resources
```

## Accessing Credentials

```bash
# Default user
kubectl get secret [cluster-name]-default-user -o jsonpath='{.data.default_user\.conf}' | base64 -d

# Custom user
kubectl get secret [cluster-name]-[user-name]-credentials -o jsonpath='{.data.password}' | base64 -d
```

## Troubleshooting

```bash
kubectl get rabbitmqcluster          # Check clusters
kubectl get queues,users,permissions # Check resources
kubectl logs -l app.kubernetes.io/name=[cluster-name] # Check logs
make help                           # Show available targets
```