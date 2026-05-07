import argparse
import os
import logging
import pxz
import json
import fnmatch
from urllib.parse import unquote

logging.basicConfig(level=logging.INFO)

cmdLineParser = argparse.ArgumentParser()

cmdLineParser.add_argument(
    "--inputFileListDir",
    required=True,
    type=str,
    help="the directory containing the files to import",
)

cmdLineParser.add_argument(
    "--inputFileList",
    required=False,
    type=str,
    help="the file to import",
)

cmdLineParser.add_argument(
    "--outputFile",
    required=True,
    type=str,
    help="the file containing the results",
)


def get_files(path):
    files = []

    if os.path.isfile(path):
        files.append(path)
    else:
        for dirpath, dirnames, filenames in os.walk(path):
            for filename in filenames:
                files.append(os.path.join(dirpath, filename))

    relativeFilePaths = []
    for file in files:
        relativeFilePaths.append(os.path.relpath(file, args.inputFileListDir))

    return relativeFilePaths


def get_all_supported_import_extensions():
    extensions = []
    formats = pxz.io.getImportFormats()
    for fmt in formats:
        for ext in fmt.extensions:
            extensions.append(ext.lower())
    return extensions


args = cmdLineParser.parse_args()

# files is a url encoded list
parsedInputPaths = []

if args.inputFileList:
    for encodedFileName in args.inputFileList.split():
        relativeFilePath = unquote(encodedFileName)
        parsedInputPaths.append(os.path.join(args.inputFileListDir, relativeFilePath))
else:
    parsedInputPaths.append(args.inputFileListDir)

# some paths might be directories, expand them and validate they are of a supported extension
supported_formats = get_all_supported_import_extensions()
logging.info("Supported formats: " + str(supported_formats))

compatibleFileSet = set()
for path in parsedInputPaths:
    for realFile in get_files(path):
        if any(fnmatch.fnmatch(realFile.lower(), ext) for ext in supported_formats):
            compatibleFileSet.add(realFile)

logging.info("Compatible files: " + str(compatibleFileSet))

# write the files to json
with open(args.outputFile, "w") as f:
    json.dump(list(compatibleFileSet), f, ensure_ascii=False)