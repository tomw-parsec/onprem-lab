VERSION := 3.2.0

update-version:
	@rm -rf ./eck-operator templates charts
	@helm repo add elastic https://helm.elastic.co
	@helm pull elastic/eck-operator --version ${VERSION} --untar
	@cp -r eck-operator/* .
	@rm -rf eck-operator
