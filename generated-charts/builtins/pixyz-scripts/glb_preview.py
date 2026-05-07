import argparse
import os
import logging
import time
import math
import sys
import pxz
import json
from urllib.parse import unquote
import fnmatch

def run_conversion(input_path, output_path):
    print(f"Starting PiXYZ conversion: '{input_path}' to '{output_path}'")
    try:
        import subprocess
        command = [
            '/usr/bin/su',
            '-',
            'pixyz',
            '-c',
            f"python3wine /opt/exportcreo.py {input_path} {output_path}"
        ]
        print(f"Executing: {' '.join(command)}")
        print(f"Executing: {' '.join(command)}")
        result = subprocess.run(command, capture_output=True, check=False)  # Don't fail on non-zero exit

        if result.returncode in (0, 15):
            print("Conversion completed successfully")
            return True
        else:
            print(f"Conversion failed with exit code: {result.returncode} {result.stdout} {result.stderr}")
            return False

    except Exception as e:
        print(f"Error during conversion: {e}", file=sys.stderr)
        return False


# FUNCTION: progress callback (mainly used by Pixyz Engine commands if supported)
progressPercent = 0
def progressCallback(progress):
    currentProgress = int(progressPercent * 100.0 + progress * stepPercent)
    progressFile = open(progressFileName, "w")
    progressFile.write(str(currentProgress) + "/100")
    progressFile.close()

# FUNCTION: increment global progress
def incrementGlobalProgress():
    global progressPercent
    progressCallback(100) # useful if command was not using the progressCallback function
    progressPercent += stepPercent

logging.basicConfig(level=logging.INFO)
logging.info("Built-in GLB Preview - Execution started...")

# get the start time
start_time = time.time()

# Parse ARGO command arguments (if any)
cmdLineParser = argparse.ArgumentParser()
cmdLineParser.add_argument("--inputFileList", dest="inputFileList", default="", type=str, help="the input file list to process (instead of processing all compatible 3d files found in the folder)")
cmdLineParser.add_argument("--outputFilenameNoExtension", dest="outputFilenameNoExtension", default="glb-preview", type=str, help="the output file name without file extension")
cmdLineParser.add_argument("--useKTX2Texture", dest="useKTX2Texture", default="1", type=str, help="use KTX format textures (default: 1 (true)")
cmdLineParser.add_argument("--useDracoCompression", dest="useDracoCompression", default="1", type=str, help="use Draco compression (default: 1 (true)")

# Parse LOCAL command arguments (if any)
cmdLineParser.add_argument("--inputFolder", dest="inputFolder", default="/workspace/inputs", type=str, help="the input folder containing the 3d files")
cmdLineParser.add_argument("--exportFolder", dest="exportFolder", default="/workspace/out", type=str, help="the folder for the exported glb file ")
cmdLineParser.add_argument("--progressFileName", dest="progressFileName", default="", type=str, help="filename to use for progress reporting ")

# Execute the parse_args() method
args = cmdLineParser.parse_args()

# Assign arguments to local variables

inputFolder = args.inputFolder
outputFilenameNoExtension = args.outputFilenameNoExtension
useKTX2Texture = args.useKTX2Texture
useDracoCompression = args.useDracoCompression
progressFileName = os.getenv("ARGO_PROGRESS_FILE", "/tmp/progress") if args.progressFileName == "" else args.progressFileName
inputFileListArray = args.inputFileList.split(" ") if args.inputFileList != "" else []

# Global variables
quality = 2  # Medium tesselation quality (default)
totalNbSteps = 10 # Base number step for progression report

# Only initialize PIXYZ if it is not initialized yet e.g. local run (done automatically on the docker image)
# A valid PixyzSDK licence is needed for this
if pxz.get_current_session() == None:
    pxz.initialize()

# Enable verbose on console
pxz.core.addConsoleVerbose(pxz.core.Verbose.INFO)
pxz.core.configureInterfaceLogger(True, True, True)

# Assign the progress callback function to Pixyz Engine
pxz.core.addProgressChangedCallback(progressCallback)

# List of supported 3D file formats
def get_all_supported_import_extensions():
    extensions = []
    extensions.append("*.pvz")
    formats = pxz.io.getImportFormats()
    for fmt in formats:
        for ext in fmt.extensions:
            extensions.append(ext.lower())
    return extensions


supported_formats = get_all_supported_import_extensions()

# Create the list of compatible 3d file found in the dataset (inlcuding subfolders)
nb_found_files = 0
compatible_file_list = []

fileListToProcess = []

if len(inputFileListArray) > 0:
    logging.info("Will search for 3d compatible files in the following list: \t" + str(inputFileListArray))
    # Prepare the list of files to verify compatibility
    for file in inputFileListArray:
        if os.path.exists(inputFolder + os.path.sep + unquote(file)):
            fileListToProcess.append(inputFolder + os.path.sep + unquote(file))
        else:
            logging.info("WARNING: could not find the following requested file: " + inputFolder + os.path.sep + unquote(file))
            continue
else:
    logging.info("Will search for 3d compatible files in the following folder: \t" + inputFolder)
    for path, subdirs, files in os.walk(inputFolder):
        for file in files:
            # Prepare the list of files to verify compatibility
            fileListToProcess.append(path + os.path.sep + file)

for file in fileListToProcess:
    if any(fnmatch.fnmatch(file.lower(), ext) for ext in supported_formats):
        logging.info("Will import file: \t" + file)
        if fnmatch.fnmatch(file.lower(), "*.pvz"):
            if run_conversion(file, file + ".pxz"):
                compatible_file_list.append(file + ".pxz")
            else:
                raise Exception(f"Conversion failed for file '{file}'")
        else:
            compatible_file_list.append(file)
        nb_found_files = nb_found_files + 1
    else:
        logging.info("Following file is not supported 3d file and has not been added to scene: \t" + file)

# If no compatible 3d files found, exit program
if nb_found_files == 0:
    logging.info("No compatible files were detected, exiting the program...")
    exit(1)

# Update step progression logic with new count
stepPercent = 1.0 / totalNbSteps
logging.info(f"Total number of steps: {totalNbSteps}")

# Import the files in a scene
pxz.io.importFiles(compatible_file_list)
incrementGlobalProgress()

# delete lines if any
pxz.algo.deleteLines([pxz.scene.getRoot()])

# Repair the BRep with a tolerance based on the model size (count as 1 step in the progress)
aabb = pxz.scene.getAABB([pxz.scene.getRoot()])
tolerance = 0.1
ratio = 0.0002
diagLength = math.sqrt(
    ((aabb.high.x - aabb.low.x) * (aabb.high.x - aabb.low.x))
    + ((aabb.high.y - aabb.low.y) * (aabb.high.y - aabb.low.y))
    + ((aabb.high.z - aabb.low.z) * (aabb.high.z - aabb.low.z))
)
ratioCompute = diagLength * ratio
tolerance = min(ratioCompute, tolerance)
pxz.algo.repairCAD([pxz.scene.getRoot()], tolerance, False)
incrementGlobalProgress()

# Tessellate to convert BRep data to polygons (count as 1 step in the progress)
tessellationPresets = [
    # MaxSag, SagRatio
    [0.01, 0.0001],  # Very High
    [0.1, 0.0002],  # High
    [0.2, 0.0003],  # Medium
    [1, 0.001],  # Low
]
pxz.algo.tessellateRelativelyToAABB(
    [pxz.scene.getRoot()],
    tessellationPresets[quality][0],
    tessellationPresets[quality][1],
    -1,
    -1,
    True, # normals
    pxz.algo.UVGenerationMode.NoUV,
    1,
    0.000000000000,
    False, # tangents are not needed if we don't have UVs nor normal maps
    False, # don't create free edges on CAD face boundaries
    False,
    False
)
incrementGlobalProgress()

pxz.scene.mergeImages([])
incrementGlobalProgress()

pxz.scene.mergeMaterials([], False)
incrementGlobalProgress()

pxz.scene.mergePartOccurrencesByMaterials([], True, pxz.scene.MergeHiddenPartsMode.Destroy, True)
incrementGlobalProgress()

pxz.core.setModuleProperty("IO", "ExportGLTFDraco", "True" if useDracoCompression == "1" else "False")
incrementGlobalProgress()

if useKTX2Texture == "1":
    pxz.core.setModuleProperty("Material", "ExportTextureFormat", "KTX2")
else:
    pxz.scene.resizeTextures(inputMode=['Occurrences',[pxz.scene.getRoot()]],resizeMode=['MaximumSize',[1024,True]],replaceTextures=True)
incrementGlobalProgress()

# rake the scene to reduce the size of the scene tree and remove empty nodes
if len(pxz.scene.listAnimations()) == 0 and len(pxz.scene.getOccurrencesWithComponent(pxz.scene.ComponentType.Joint)) == 0:
    pxz.scene.rake(pxz.scene.getRoot(), True)

triCountBefore = pxz.scene.getPolygonCount([pxz.scene.getRoot()], True)
pxz.algo.decimateTarget([], ["triangleCount", 500000], pxz.algo.UVImportanceEnum.PreserveSeamsAndReduceDeformation, False, 1500000, False)
triCountAfter = pxz.scene.getPolygonCount([pxz.scene.getRoot()], True)
hasBeenDecimated = triCountAfter < triCountBefore
incrementGlobalProgress()

# Create export folder if not exist
if not (os.path.exists(args.exportFolder)):
    os.makedirs(args.exportFolder)

# Export the scene to glb format (count as 1 step in the progress)
pxz.io.exportScene(args.exportFolder + os.path.sep + outputFilenameNoExtension + ".glb")

# Export the JSON containing the output of the workflow
try:
    file_path = args.exportFolder + os.path.sep + outputFilenameNoExtension + "_glb_preview.json"
    with open(file_path, 'w') as file:
        file.write(json.dumps({
            'has_been_decimated': hasBeenDecimated
        }))
    logging.info(f"JSON written successfully to: {file_path}")
except Exception as e:
    logging.info(f"Error writing JSON file: {e}")
    exit(1)
incrementGlobalProgress()

# set progress to 100% since in case calculation error
progressFile = open(progressFileName, "w")
progressFile.write("100/100")
progressFile.close()

# get the end time 
end_time = time.time() 

# get the execution time 
elapsed_time = end_time - start_time 
logging.info("Built-in GLB Preview - Execution time: %.2f seconds", elapsed_time)

# Write a file to notify execution reached the end of this code 
# (useful to exit gracefully using entrypoint check even if Pixyz Core Dump is generated at execution unload of memory)
logging.info("INFO: Writing file to notify code reached the end of execution correctly...")
with open("/workspace/pixyz_exec_status", "w") as f:
    f.write("OK_PXZ_EXEC")
    f.close()

exit(0)
