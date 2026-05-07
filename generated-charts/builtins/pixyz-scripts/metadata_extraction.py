import argparse
import os
import logging
import time
import sys
import pxz
from math import *
from urllib.parse import unquote
import json
import fnmatch

# **********************************
# Helper functions
# **********************************
def point_sub(pt1: pxz.geom.Point3, pt2: pxz.geom.Point3) -> pxz.geom.Point3:
    return pxz.geom.Point3(pt1.x - pt2.x, pt1.y - pt2.y, pt1.z - pt2.z)

def point_add(pt1: pxz.geom.Point3, pt2: pxz.geom.Point3) -> pxz.geom.Point3:
    return pxz.geom.Point3(pt1.x + pt2.x, pt1.y + pt2.y, pt1.z + pt2.z)

def dot_product(pt1: pxz.geom.Point3, pt2: pxz.geom.Point3) -> pxz.geom.Point3:
    return pt1.x * pt2.x + pt1.y * pt2.y + pt1.z * pt2.z


def vector_length(v: pxz.geom.Point3) -> float:
    return sqrt(dot_product(v, v))


def aabb_diag_length(aabb: pxz.geom.AABB) -> float:
    return vector_length(point_sub(aabb.high, aabb.low))

def aabb_center(aabb: pxz.geom.AABB) -> pxz.geom.Point3:
    center = point_add(aabb.low, aabb.high)
    center.x = center.x * 0.5
    center.y = center.y * 0.5
    center.z = center.z * 0.5
    return center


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

# FUNCTION: increment global progess
def incrementGlobalProgress():
    global progressPercent
    progressCallback(100) # useful if command was not using the progressCallback function
    progressPercent += stepPercent

logging.basicConfig(level=logging.INFO)
logging.info("Built-in Metadata Extraction - Execution started...")

# get the start time
start_time = time.time()

# Parse ARGO command arguments (if any)
cmdLineParser = argparse.ArgumentParser()
cmdLineParser.add_argument("--inputFileList", dest="inputFileList", type=str, default="", help="the input file list to process (instead of processing all compatible 3d files found in the folder) (default: '')")
cmdLineParser.add_argument("--outputFolder", dest="outputFolder", default=".", type=str, help="the folder name (URL encoded) for the exported metadata file (default: '.')")
cmdLineParser.add_argument("--outputFileName", dest="outputFileName", default="metadata", type=str, help="the output file name (URL encoded) (default: 'metadata')")

# Parse LOCAL command arguments (if any)
cmdLineParser.add_argument("--inputFolder", dest="inputFolder", default="/workspace/inputs", type=str, help="the input folder containing the 3d files ")
cmdLineParser.add_argument("--progressFileName", dest="progressFileName", default="", type=str, help="filename to use for progress reporting ")

# Execute the parse_args() method
args = cmdLineParser.parse_args()

baseOutputFolder = "/workspace/out/" # Default base for output folder

# Assign arguments to local variables
inputFolder = args.inputFolder
outputFolder = unquote(args.outputFolder)
outputFileName = unquote(args.outputFileName)
progressFileName = os.getenv("ARGO_PROGRESS_FILE", "/tmp/progress") if args.progressFileName == "" else args.progressFileName

inputFileListArray = args.inputFileList.split(" ") if args.inputFileList != "" else []

# Global variables
totalNbSteps = 18 # Base number step for progression report
    
# Only initialize PIXYZ if it is not initialized yet e.g. local run (done automatically on the docker image)
# A valid PixyzSDK licence is needed for this
if pxz.get_current_session() == None:
    pxz.initialize()
    # Set Windows system base folder for output
    baseOutputFolder = "./io/out/"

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
            logging.info("ERROR: could not find the following requested file: " + inputFolder + os.path.sep + unquote(file))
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

# General code to get the scene information
root = pxz.scene.getRoot()
aabb = pxz.scene.getAABB([root])
diagLength = aabb_diag_length(aabb)
aabbCtr = aabb_center(aabb)
bounding_box_center = [round(aabbCtr.x, 2), round(aabbCtr.y, 2), round(aabbCtr.z, 2)]
allOccurrences = pxz.scene.getSubTree(root, 0, -1).occurrences
incrementGlobalProgress()
partComponents = pxz.scene.getComponentByOccurrence(pxz.scene.getPartOccurrences(), pxz.scene.ComponentType.Part, True)
meshes = pxz.scene.getPartsMeshes(partComponents)
meshDefs = pxz.polygonal.getMeshDefinitions(meshes)
brepModels = pxz.scene.getPartsModels(partComponents)
incrementGlobalProgress()

# Repair the BRep with a tolerance based on the model size (count as 1 step in the progress)
tolerance = 0.1
ratio = 0.0002
ratioCompute = diagLength * ratio
tolerance = min(ratioCompute, tolerance)
pxz.algo.repairCAD([root], tolerance, False)
incrementGlobalProgress()

# Tessellate to convert BRep data to polygons (count as 1 step in the progress)
quality = 2  # Medium tesselation quality (default)
tessellationPresets = [
    # MaxSag, SagRatio
    [0.01, 0.0001],  # Very High
    [0.1, 0.0002],  # High
    [0.2, 0.0003],  # Medium
    [1, 0.001],  # Low
]
pxz.algo.tessellateRelativelyToAABB(
    [root],
    tessellationPresets[quality][0],
    tessellationPresets[quality][1],
    -1,
    -1,
    True,
    0,
    1,
    0.000000000000,
    True,
    False,
    False,
    False,
)
incrementGlobalProgress()

# Triangle count
triangle_count = pxz.scene.getPolygonCount([root], True, False, False)
incrementGlobalProgress()

# Vertex Count
vertex_count = pxz.scene.getVertexCount([root], countPoints=True)
incrementGlobalProgress()

# Material count
materials = pxz.material.getAllMaterials()
material_count = len(materials)
material_names = pxz.core.getProperties(materials, "Name")
incrementGlobalProgress()

# Get textures count
all_images = pxz.material.getAllImages()
textures_count = len(all_images)
incrementGlobalProgress()

# Get texture name list and max size
texture_names = []
sizes = pxz.material.getImagesSizes(all_images)
max_texture_size = 0
if sizes['widths']:
    max_texture_size = max(max(sizes['widths']), max(sizes['heights']))
texture_names = pxz.core.getProperties(all_images,"Name")
incrementGlobalProgress()

# Part count
part_count = len(pxz.scene.getPartOccurrences(root))
incrementGlobalProgress()

# Has BRep
has_brep = any(brepModels)

# Has vertex color, polygon, pointcloud, max uv channel
has_vertex_colors = False
has_mesh = False
has_pointcloud = False
max_uv_channel = -1
for meshDef in meshDefs:
    if meshDef.uvChannels:
        max_uv_channel = max(max(meshDef.uvChannels),max_uv_channel)
    if meshDef.triangles or meshDef.quadrangles:
        has_mesh = True
    if meshDef.points:
        has_pointcloud = True
    if meshDef.vertexColors or meshDef.pointsColors:
        has_vertex_colors = True
incrementGlobalProgress()

# Has UVs
has_uvs = False
for meshDef in meshDefs:
    if len(meshDef.uvs) > 0:
        has_uvs = True
        break
incrementGlobalProgress()

# Is Rigged
rigged_occurrences = pxz.scene.getOccurrencesWithComponent(pxz.scene.ComponentType.Joint)
is_rigged = len(rigged_occurrences) > 0
incrementGlobalProgress()

# Is Animated
is_animated = len(pxz.scene.listAnimations()) > 0
incrementGlobalProgress()

# Has Lights
light_occurrences = pxz.scene.getOccurrencesWithComponent(pxz.scene.ComponentType.Light)
light_count = len(light_occurrences)
incrementGlobalProgress()

# Bounding box diag
bounding_box_size = round(diagLength, 2)
incrementGlobalProgress()

meshInfos = pxz.scene.getTessellationInfos(pxz.scene.getRoot())
print(meshInfos)
is_closed = (meshInfos['boundaryEdgeCount'] + meshInfos['nonManifoldEdgeCount']) == 0


vertex_to_triangle_ratio = 0
if triangle_count > 0:
    vertex_to_triangle_ratio = float(vertex_count) / float(triangle_count)

final_json_struct = {
    "triangle_count": triangle_count,
    "vertex_count": vertex_count,
    "vertex_to_triangle_ratio": vertex_to_triangle_ratio,
    "material_count": material_count,
    "material_name_list": material_names,
    "textures_count": textures_count,
    "texture_name_list": texture_names,
    "max_texture_size": max_texture_size,
    "part_count": part_count,
    "has_mesh": has_mesh,
    "has_brep": has_brep,
    "has_point": has_pointcloud,
    "has_vertex_colors": has_vertex_colors,
    "has_uvs": has_uvs,
    "max_uv_channel": max_uv_channel,
    "is_closed": is_closed,
    "is_rigged": is_rigged,
    "is_animated": is_animated,
    "light_count": light_count,
    "bounding_box_size": bounding_box_size,
    "bounding_box_center": bounding_box_center
}

# Log results
logging.info("Final Metadata extracted: " + str(final_json_struct))

# Create export folder if not exist
if not (os.path.exists(baseOutputFolder + outputFolder)):
    os.makedirs(baseOutputFolder + outputFolder)

try:
    file_path = baseOutputFolder + os.path.sep + outputFolder + os.path.sep + outputFileName + ".json"
    with open(file_path, 'w') as file:
        file.write(json.dumps(final_json_struct))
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
logging.info("Built-in Metadata Extraction - Execution time: %.2f seconds", elapsed_time)

# Write a file to notify execution reached the end of this code 
# (useful to exit gracefully using entrypoint check even if Pixyz Core Dump is generated at execution unload of memory)
logging.info("INFO: Writing file to notify code reached the end of execution correctly...")
with open("/workspace/pixyz_exec_status", "w") as f:
    f.write("OK_PXZ_EXEC")
    f.close()

exit(0)
