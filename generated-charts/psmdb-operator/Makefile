VERSION := 1.21.2
# To use, update value of VERSION
update-version:
	find . -maxdepth 1 -type f ! -name 'Makefile' ! -name 'values.added.yaml' -delete
	find . -maxdepth 1 -type d ! -name '.' -exec rm -rf {} +
	helm repo add percona https://percona.github.io/percona-helm-charts/
	helm pull percona/psmdb-operator --version ${VERSION}  --untar
	mv psmdb-operator/* .
	rm -rf psmdb-operator