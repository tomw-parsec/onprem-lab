import argparse
import math
import os
import logging
import time
import sys
from pxz import core, scene, geom, algo, io, initialize, get_current_session
import fnmatch
from urllib.parse import unquote

SIZE_TARGET = 10000  # in mm


# **************************************************************
# General functions / classes
# **************************************************************
class Utils:
    @staticmethod
    def point_sub(pt1, pt2):
        return geom.Point3(pt1.x - pt2.x, pt1.y - pt2.y, pt1.z - pt2.z)

    @staticmethod
    def dot_product(pt1, pt2):
        return pt1.x * pt2.x + pt1.y * pt2.y + pt1.z * pt2.z

    @staticmethod
    def vector_length(v):
        return math.sqrt(Utils.dot_product(v, v))

    @staticmethod
    def get_size(occurrence):
        """
        Returns the bounding box diagonal size in mm
        """
        aabb = scene.getAABB([occurrence])
        return Utils.vector_length(Utils.point_sub(aabb.high, aabb.low))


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


def exportFiles(outputFolder, outputFileName, outputExtensions, separateFolder):
    logging.info(f"Export {len(outputExtensions)} files")
    for extension in outputExtensions:
        exportOutputPath = ""
        if separateFolder:
            exportOutputPath = os.path.join(outputFolder, extension)
            if not os.path.exists(exportOutputPath):
                os.makedirs(exportOutputPath)
        else:
            exportOutputPath = outputFolder

        exportFilePath = os.path.join(exportOutputPath, outputFileName + extension)
        io.exportScene(exportFilePath)
    incrementGlobalProgress()



def runPolygonTarget(inputFiles, targetStrategy, targetRatioOrPolyCount, enableMerging, enableDelete):
    core.setModuleProperty("IO", "LoadPMI", "False")
    core.setModuleProperty("IO", "LoadHidden", "False")

    importFailed = False
    root = 0

    try:
        # put it in try catch block so we can reset IO module properties
        io.importFiles(inputFiles)
        incrementGlobalProgress()
        root = scene.getRoot()
    except Exception as e:
        core.setInteractiveMode(True)
        core.message(e)
        core.setInteractiveMode(False)
        importFailed = True

    if importFailed:
        return

    size = Utils.get_size(root)

    prepare_file(root, size)
    incrementGlobalProgress()

    logging.info("runPolygonTarget() - Preparation")

    optimize_mesh(root, targetStrategy, targetRatioOrPolyCount, enableDelete, size)
    incrementGlobalProgress()

    if enableMerging:
        root = optimize_product_structure(root)
        incrementGlobalProgress()

    # Simple default UV generation        
    algo.mapUvOnAABB([root], False, 300.0, 0, False)
    incrementGlobalProgress()

    # Create tangents
    algo.createTangents([root], 0, True)
    incrementGlobalProgress()

    center_model(root, min(SIZE_TARGET, size) / size)
    incrementGlobalProgress()


def is_mesh_optimized(root, targetStrategy, target_polygon):

    if targetStrategy != "triangleCount":
        return False

    return scene.getPolygonCount([root], True, False, False) <= target_polygon


def optimize_mesh(root, targetStrategy, targetRatioOrPolyCount, enable_delete, size):

    if is_mesh_optimized(root, targetStrategy, targetRatioOrPolyCount):
        return

    if enable_delete:
        # Delete duplicated
        myDuplicatedParts = scene.findDuplicatedPartOccurrences(root, 0.010000, 0.100000, 0.010000, 0.100000)
        scene.deleteOccurrences(myDuplicatedParts)
        logging.info(f"Removed {len(myDuplicatedParts)} duplicated parts")

    if is_mesh_optimized(root, targetStrategy, targetRatioOrPolyCount):
        return

    if enable_delete:
        # Delete small parts (less than 2% of global model size)
        myOccByMaxList = scene.findPartOccurrencesByMaximumSize([root], size / 50, -1.000000)
        scene.deleteOccurrences(myOccByMaxList)
        logging.info(f"Removed {len(myOccByMaxList)} small Parts")

    if is_mesh_optimized(root, targetStrategy, targetRatioOrPolyCount):
        return

    if enable_delete:
        # Hidden polygons removal: sphere count to 32 to avoid mistakes
        algo.removeOccludedGeometries([root], 2, 1024, 32, 90.000000, False)
        logging.info("Hidden Parts")

    if is_mesh_optimized(root, targetStrategy, targetRatioOrPolyCount):
        return

    # Decimate target to target_polygon
    algo.decimateTarget([root], [targetStrategy, targetRatioOrPolyCount], 1,
                        False, 5000000)
    logging.info(f"Decimate target with {targetStrategy} and {targetRatioOrPolyCount}")

    logging.info("Re-create Normals")
    algo.createNormals([root], -1, False)


def optimize_product_structure(root):
    scene.mergePartOccurrencesByMaterials([root], True, scene.MergeHiddenPartsMode.Destroy, True)
    logging.info("Merge")

    # Clean tree
    root = scene.getRoot()
    if len(scene.listAnimations()) == 0 and len(scene.getOccurrencesWithComponent(scene.ComponentType.Joint)) == 0:
        scene.rake(root, False)
        scene.compress()
    return scene.getRoot()


def center_model(root, scale, convert_to_y_up=False):
    aabb = scene.getAABB([root])
    center = [(x + y) / 2 for x, y in
              zip([aabb.low.x, aabb.low.y, aabb.low.z], [aabb.high.x, aabb.high.y, aabb.high.z])]
    translationMatrix = [[1, 0, 0, -center[0]],
                         [0, 1, 0, -center[1]],
                         [0, 0, 1, -center[2]],
                         [0, 0, 0, 1]]

    scene.applyTransformation(root, translationMatrix)

    if round(scale, 6) != 0.0:
        scaleMatrix = [[scale, 0, 0, 0],
                       [0, scale, 0, 0],
                       [0, 0, scale, 0],
                       [0, 0, 0, 1]]
        scene.applyTransformation(root, scaleMatrix)

    if convert_to_y_up:
        scene.applyTransformation(root, [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]])


def prepare_file(root, size):
    # adaptive size for small objects
    if size < 1000:
        base_size = size / 10000
    else:
        base_size = 0.1

    algo.repairMesh([root], base_size, True, False)
    algo.createNormals([root], -1.000000, False, False)
    algo.repairCAD([root], base_size, False)
    algo.tessellate([root], base_size * 2, -1, -1, True, 0, 1, 0.000000, True, False, True, False)
    scene.mergeMaterials()
    algo.deletePatches([root], True)
    algo.deleteLines([root])
    algo.deleteFreeVertices([root])


# **************************************************************
# Start of the workflow code
# **************************************************************

# FUNCTION: progress callback (mainly used by Pixyz Engine commands if supported)
progressPercent = 0


def progressCallback(progress):
    currentProgress = int(progressPercent * 100.0 + progress * stepPercent)
    progressFile = open(progressFileName, "w")
    progressFile.write(str(currentProgress) + "/100")
    logging.info("Progress: " + str(currentProgress) + "/100")
    progressFile.close()


# FUNCTION: increment global progess
def incrementGlobalProgress():
    global progressPercent
    progressCallback(100)  # useful if command was not using the progressCallback function
    progressPercent += stepPercent

def str_to_bool(value):
    if value.lower() in {'true', 'yes', '1'}:
        return True
    elif value.lower() in {'false', 'no', '0'}:
        return False
    else:
        raise argparse.ArgumentTypeError(f"Invalid boolean value: {value}")

# Set logger settings
logging.basicConfig(level=logging.INFO)
logging.info("Built-in Generic Polygon Target - Execution started...")

# get the start time
start_time = time.time()

cmdLineParser = argparse.ArgumentParser()
cmdLineParser.add_argument("--inputFileList", dest="inputFileList", type=str, default="",
                           help="the input file list to process (instead of processing all compatible 3d files found in the folder) (default: '')")
cmdLineParser.add_argument("--outputFolder", dest="outputFolder", default=".", type=str,
                           help="the folder for the exported file (default: .)")
cmdLineParser.add_argument("--outputFilenameNoExtension", dest="outputFilenameNoExtension", default="output", type=str,
                           help="the output file name without file extension (default: 'output')")
cmdLineParser.add_argument("--outputFileExtList", dest="outputFileExtList", type=str, default="glb",
                           help="REQUIRED - Output file extensions (default: 'glb') (Available options: '.pxz', '.fbx', '.3dxml', '.dae', '.stl', '.jt', '.obj', '.gltf', '.glb', '.usdz', '.usda', '.usdc', '.wrl', '.vrml', '.prefab', '.prc', '.pdf')")
cmdLineParser.add_argument("--doMerge", dest="doMerge", default=False, type=str_to_bool,
                           help="Enable product structure optimization (reduce draw calls, but combined objects won't move separately) (default: '0')")
cmdLineParser.add_argument("--doDeleteObjects", dest="doDeleteObjects", default=False, type=str_to_bool,
                           help="Enable some optimizations that will remove objects (delete duplicated, delete small parts, delete hidden parts) (default: '0')")

# Parse LOCAL command arguments (if any)
cmdLineParser.add_argument("--inputFolder", dest="inputFolder", default="/workspace/inputs", type=str,
                           help="the input folder containing the 3d files ")
cmdLineParser.add_argument("--progressFileName", dest="progressFileName", default="", type=str,
                           help="filename to use for progress reporting ")

cmdLineParser.add_argument("--polygonTargetStrategy", dest="polygonTargetStrategy", default="ratio", type=str,
                           help="choose a strategy to decimate your mesh between ratio or triangleCount (default: ratio)")
cmdLineParser.add_argument("--polygonTargetRatioOrTriangleCount", dest="polygonTargetRatioOrTriangleCount",
                           default="100", type=float,
                           help="specify a ration between [0-100] or a unsigned triangle count (default: 100")

cmdLineParser.add_argument("--separateOutputsByFolder", dest="separateOutputsByFolder", default=False, type=str_to_bool,
                           help="Enable the folder creation for each output chosen (default: '0')")


# Execute the parse_args() method
args = cmdLineParser.parse_args()

# Assign arguments to local variables
inputFolder = args.inputFolder
outputFolder = unquote(args.outputFolder)
outputFilenameNoExtension = args.outputFilenameNoExtension
progressFileName = os.getenv("ARGO_PROGRESS_FILE",
                             "/tmp/progress") if args.progressFileName == "" else args.progressFileName
inputFileList = args.inputFileList
doMerge = args.doMerge
doDeleteObjects = args.doDeleteObjects

baseOutputFolder = "/workspace/out/"  # Default base for output folder
separateOutputsByFolder = args.separateOutputsByFolder
inputFileListArray = args.inputFileList.split(" ") if args.inputFileList != "" else []

if (args.polygonTargetStrategy != "triangleCount" and args.polygonTargetStrategy != "ratio"):
    logging.error("--polygonTargetStrategy parameter must be either 'triangleCount' or 'ratio'")
    exit(1)
polygonTargetStrategy = args.polygonTargetStrategy

if args.polygonTargetRatioOrTriangleCount < 0 :
    logging.error("--polygonTargetRatioOrTriangleCount parameter must be positive")
    exit(1)
if polygonTargetStrategy == "ratio" and args.polygonTargetRatioOrTriangleCount > 100:
    logging.error("--polygonTargetRatioOrTriangleCount parameter must be clamped in [0-100] for 'ratio' strategy")
    exit(1)

# Validate anyway
if polygonTargetStrategy == "triangleCount":
    polygonTargetRatioOrTriangleCount = int(abs(args.polygonTargetRatioOrTriangleCount))  # use unsigned integer only
else:
    polygonTargetRatioOrTriangleCount = max(0, min(args.polygonTargetRatioOrTriangleCount,
                                                   100))  # clamp value between 0 and 100

totalNbSteps = 7  # Base number step for progression report

# A valid PixyzSDK licence is needed for this
if get_current_session() == None:
    initialize()
    # Set local  base folder for output
    baseOutputFolder = "./io/out/"

# List of supported EXPORT 3D file formats
supported_export_formats = ["pxz", "fbx", "3dxml", "dae",
                            "stl", "jt", "obj", "gltf", "glb", "usdz",
                            "usda", "usdc", "wrl", "vrml", "prefab", "prc", "pdf"]

outputFileExtList = args.outputFileExtList.split(" ") if args.outputFileExtList != "" else []
outputFileExtListChecked = []
for outputFileExt in outputFileExtList:
    if outputFileExt.lower() in supported_export_formats:
        outputFileExtListChecked.append(outputFileExt.lower())
    else:
        logging.warning(f"Invalid output file format {outputFileExt}. Format will be skipped")

if len(outputFileExtListChecked) == 0:
    logging.info(f"Unsupported output file extension found in {outputFileExtList}. Will use the default 'glb' value")
    outputFileExtListChecked.append("glb")
else:
    logging.info(f"Using the following output file extension(s): {outputFileExtListChecked}")

outputFileExtList = outputFileExtListChecked

# List of supported IMPORT 3D file formats
supported_import_formats = ['*.3ds', '*.3mf', '*.3dxml', '*.sat', '*.sab', '*.cgr', '*.catpart', '*.catproduct',
                            '*.model', '*.catshape', '*.dae', '*.pvz', '*.pvs', '*.csb', '*.dgn', '*.dwg', '*.dxf',
                            '*.e57', '*.fbx', '*.gds', '*.gltf', '*.glb', '*.ifc', '*.igs', '*.iges', '*.iam', '*.ipt',
                            '*.jt', '*.nwc', '*.nwd', '*.prt', '*.prt.*', '*.neu', '*.neu.*', '*.xas', '*.xas.*',
                            '*.xpr', '*.xpr.*', '*.obj', '*.plmxml', '*.ply', '*.prc', '*.pts', '*.x_t', '*.x_b',
                            '*.p_t', '*.p_b', '*.xmt', '*.xmt_txt', '*.xmt_bin', '*.pdf', '*.pxz', '*.pvz', '*.prc', '*.rvm',
                            '*.rvt', '*.rfa', '*.3dm', '*.par', '*.asm', '*.asm.*', '*.pwd', '*.psm', '*.sldasm',
                            '*.sldprt', '*.stp', '*.step', '*.stpz', '*.stepz', '*.stpx', '*.stpxz', '*.stl', '*.u3d',
                            '*.usd', '*.usdz', '*.usda', '*.usdc', '*.vda', '*.wrl', '*.vrml']

# Create the list of compatible 3d file found in the dataset (inlcuding subfolders)
nb_found_files = 0
compatible_file_list = []

fileListToProcess = []

if len(inputFileListArray) > 0:
    logging.info("Will search for 3d compatible files in the following list: \t" + str(inputFileListArray))
    # Prepare the list of files to verify compatibility
    for file in inputFileListArray:
        filePath = os.path.join(inputFolder, unquote(file))
        if os.path.exists(filePath):
            fileListToProcess.append(filePath)
        else:
            logging.warning(
                "ERROR: could not find the following requested file: " + filePath)
            continue
else:
    logging.info("Will search for 3d compatible files in the following folder: \t" + inputFolder)
    for path, subdirs, files in os.walk(inputFolder):
        for file in files:
            # Prepare the list of files to verify compatibility
            fileListToProcess.append(os.path.join(inputFolder, file))

for file in fileListToProcess:
    if any(fnmatch.fnmatch(file.lower(), ext) for ext in supported_import_formats):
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

# Enable verbose on console
core.addConsoleVerbose(core.Verbose.INFO)
core.configureInterfaceLogger(True, True, True)

# Update step progression logic with new count
if doMerge:
    totalNbSteps = totalNbSteps + 1

stepPercent = 1.0 / totalNbSteps
logging.info(f"Total number of steps: {totalNbSteps}")

# Create export folder if not exist
if not (os.path.exists(baseOutputFolder + outputFolder)):
    os.makedirs(baseOutputFolder + outputFolder)

runPolygonTarget(compatible_file_list, polygonTargetStrategy, polygonTargetRatioOrTriangleCount, doMerge,
                 doDeleteObjects)
destinationPath = os.path.join(baseOutputFolder, outputFolder)
exportFiles(destinationPath, outputFilenameNoExtension + ".", outputFileExtList, separateOutputsByFolder)

# set progress to 100% since in case calculation error
progressFile = open(progressFileName, "w")
progressFile.write("100/100")
progressFile.close()
logging.info("Progress: " + "100/100")

# get the end time
end_time = time.time()

# get the execution time 
elapsed_time = end_time - start_time
logging.info("Built-in Generic Polygon Target - Execution time: %.2f seconds", elapsed_time)

# Write a file to notify execution reached the end of this code 
# (useful to exit gracefully using entrypoint check even if Pixyz Core Dump is generated at execution unload of memory)
logging.info("INFO: Writing file to notify code reached the end of execution correctly...")
with open("/workspace/pixyz_exec_status", "w") as f:
    f.write("OK_PXZ_EXEC")
    f.close()

exit(0)
