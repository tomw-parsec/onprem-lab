VERSION := 1.21.1

# To use, update value of VERSION
update-version:
	find . -maxdepth 1 -type f ! -name 'Makefile' ! -name 'values.added.yaml' -delete
	find . -maxdepth 1 -type d ! -name '.' -exec rm -rf {} +
	helm repo add percona https://percona.github.io/percona-helm-charts/
	helm pull percona/psmdb-db --version ${VERSION}  --untar
	mv psmdb-db/* .
	rm -rf psmdb-db