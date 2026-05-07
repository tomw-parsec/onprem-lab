import argparse

import json

import os


cmdLineParser = argparse.ArgumentParser()


cmdLineParser.add_argument(
    "--outputFile",
    required=True,
    type=str,
    help="the file containing the results",
)


cmdLineParser.add_argument(
    "--publisherVersion",
    required=True,
    type=str,
    help="version of the publisher",
)


cmdLineParser.add_argument(
    "--publisherName",
    required=True,
    type=str,
    help="the file containing the results",
)


args = cmdLineParser.parse_args()


# Data to be written

publisherInfo = {"name": args.publisherName, "version":
args.publisherVersion}


# write the files to json

os.makedirs(os.path.dirname(args.outputFile), exist_ok=True)

with open(args.outputFile, "w") as f:
    json.dump(publisherInfo, f, ensure_ascii=False)