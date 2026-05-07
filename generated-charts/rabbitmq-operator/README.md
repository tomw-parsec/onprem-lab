# RabbitMQ Cluster Operator

Deploys RabbitMQ operators with automated CRD management and testing capabilities.

## Quick Start

```bash
# Install prerequisites (macOS)
brew install yq curl

# Setup CRDs
make extract-crds

# Test deployment
make test-queue
```

## Prerequisites

- `curl` for downloading release files
- `yq` v4+ for YAML processing
- `kubectl` for Kubernetes access

## Configuration

The Makefile supports version targeting:

```yaml
# Use specific versions
CLUSTER_OPERATOR_VERSION: v2.16.1
MESSAGING_TOPOLOGY_VERSION: v1.17.4
```

## Testing

```bash
make test-queue          # Test RabbitMQ functionality
make deploy-test-pod     # Deploy test client
make cleanup-test-pod    # Remove test resources
make help               # Show all commands
```

## Directory Structure

```
├── cluster-operator.yml              # Downloaded release
├── messaging-topology-operator.yaml  # Downloaded release
├── crds/                             # Extracted CRDs
│   ├── cluster-operator/
│   └── messaging-topology-operator/
└── templates/                        # Helm templates
```

## Essential Commands

```bash
make extract-crds      # Download and extract all CRDs
make clean-all         # Clean up everything
make download-releases # Download operator releases
```

## Troubleshooting

```bash
make clean-all && make extract-crds    # Reset and rebuild
make help                              # Show available targets
ls -la crds/                          # Verify CRDs extracted
```