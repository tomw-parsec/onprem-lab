import argparse
import math
import os
import logging
import time
import sys
import pxz
from pxz import *
import re
from PIL import Image
from urllib.parse import unquote
import fnmatch


# get the start time
start_time = time.time()

# Parse ARGO command arguments (if any)
cmdLineParser = argparse.ArgumentParser()
cmdLineParser.add_argument("--useEnvLight", dest="useEnvLight", default="1", type=str,
                           help="use the default environment map for lighting of the scene (default: 1 (true)")
cmdLineParser.add_argument("--resolution", dest="resolution", default="1024 1024", type=str,
                           help="the custom thumbnail dimension represented in the format:  width height (default: 1024 1024 ; Min value: 128)")
cmdLineParser.add_argument("--turntableNbFrames", dest="turntableNbFrames", default=0, type=int,
                           help="Number of frames for creating a turntable (0 will generate NO turntable) (default: 0)")
cmdLineParser.add_argument("--turntableSaveAsIndividualImages", dest="turntableSaveAsIndividualImages", default="0",
                           type=str,
                           help="For the turntable generation, save individual files for every frame ('0'=false / '1'=true) (default: 0 (false))")
cmdLineParser.add_argument("--turntableSaveAsImageStripe", dest="turntableSaveAsImageStripe", default="0", type=str,
                           help="For the turntable generation, save result as a PNG image stripe ('0'=false / '1'=true) (default: 0 (false))")
cmdLineParser.add_argument("--turntableSaveAsAnimation", dest="turntableSaveAsAnimation", default="1", type=str,
                           help="For the turntable generation, save result as a Webp animation ('0'=false / '1'=true) (default: 1 (true))")
cmdLineParser.add_argument("--inputFileList", dest="inputFileList", type=str, default="",
                           help="the input file list to process (instead of processing all compatible 3d files found in the folder) (default: [])")
cmdLineParser.add_argument("--customEnvLight", dest="customEnvLight", default="", type=str,
                           help="full path to the custom HDR environment map file in the dataset to use for lighting of the scene (default: '')")
cmdLineParser.add_argument("--envLightRotation", dest="envLightRotation", default=81, type=int,
                           help="environment map rotation (between 0 and 360) for lighting of the scene (default: 0)")
cmdLineParser.add_argument("--outputFolder", dest="outputFolder", default=".", type=str,
                           help="the folder for the exported thumbnail file (default: .)")
cmdLineParser.add_argument("--views", dest="views", default="front left top persFrontLeftTop", type=str,
                           help="List of different views to render the thumbnails (default: ['front', 'left', 'top', 'persFrontLeftTop']) (Available options: 'front', 'back', 'left', 'right', 'top', 'bottom', 'persFrontLeftTop')")
cmdLineParser.add_argument("--outputPrefix", dest="outputPrefix", default="preview", type=str,
                           help="Output file prefix (default: 'preview')")
cmdLineParser.add_argument("--outputSuffix", dest="outputSuffix", default="", type=str,
                           help="Output file suffix (default: '')")
cmdLineParser.add_argument("--outputFileExt", dest="outputFileExt", default="png", type=str,
                           help="Output file extension (default: 'png') (Available options: 'jpg', 'png', 'webp')")
cmdLineParser.add_argument("--backgroundColorRGBA", dest="backgroundColorRGBA", default="", type=str,
                           help="Background color in RGBA of the scene (default: '')")
cmdLineParser.add_argument("--forceConvertZUpToYUp", dest="forceConvertZUpToYUp", default="0", type=str,
                           help="Force a conversion of Z-Up to Y-Up (normally detected by Pixyz Engine and automaticaly corrected) ('0'=false / '1'=true) (default: 0 (false))")

# Parse LOCAL command arguments (if any)
cmdLineParser.add_argument("--inputFolder", dest="inputFolder", default="/workspace/inputs", type=str,
                           help="the input folder containing the 3d files ")
cmdLineParser.add_argument("--progressFileName", dest="progressFileName", default="", type=str,
                           help="filename to use for progress reporting ")

# Execute the parse_args() method
args = cmdLineParser.parse_args()




def progressCallback(progress):
    currentProgress = int(progressPercent * 100.0 + progress * stepPercent)
    progressFile = open(progressFileName, "w")
    progressFile.write(str(currentProgress) + "/100")
    progressFile.close()


# FUNCTION: increment global progess
def incrementGlobalProgress():
    global progressPercent
    progressCallback(100)  # useful if command was not using the progressCallback function
    progressPercent += stepPercent


# FUNCTION: thumbnail screenshot
def thumbnailScreenshot(viewName, occurrence, angleX, angleY, angleZ):

    originalMat = scene.getLocalMatrix(occurrence)
    trs = geom.toTRS(originalMat)
    r = pxz.geom.Point3(angleX, angleY, angleZ)
    newMat = geom.fromTRS(trs[0], r, trs[2])
    scene.setLocalMatrix(occurrence, newMat)

    # Trick to prevent first image to not render correctly on eCPU. Do not remove
    pxz.view.refreshViewer(viewer)

    destination = os.path.join(outputFolderPath, outputPrefix + "_" + viewName + (
        ("_" + outputSuffix) if outputSuffix != "" else "") + "." + outputFileExt)
    logging.info(f"Generating thumbnail for {viewName} view: {destination}")
    if outputFileExt == "webp":
        destination_temp = os.path.join(outputFolderPath, viewName + "_temp.jpg")
        im = Image.open(destination_temp)
        im.save(destination, "webp", lossless=True)
        os.remove(destination_temp)
    else:
        pxz.view.takeScreenshot(destination, viewer)

    scene.setLocalMatrix(occurrence, originalMat)
    incrementGlobalProgress()

def localTranslate(occurrence: scene.Occurrence, vec3: geom.Point3):
    matrix = scene.getLocalMatrix(occurrence)
    trs = geom.toTRS(matrix)
    matrix = geom.fromTRS(addPoint3(trs[0], vec3), trs[1], trs[2])
    scene.setLocalMatrix(occurrence, matrix)

def addPoint3(v1: geom.Point3, v2: geom.Point3) -> geom.Point3:
    return geom.Point3(v1.x + v2.x, v1.y + v2.y, v1.z + v2.z)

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


logging.basicConfig(level=logging.INFO)
logging.info("Built-in Thumbnail Generator - Execution started...")


# FUNCTION: progress callback (mainly used by Pixyz Engine commands if supported)
progressPercent = 0


# Check is a previous execution already generated result files and exit if any
file_path = "/workspace/pixyz_exec_status"
if os.path.exists(file_path):
    with open(file_path, "r") as f:
        content = f.read().strip()
    if content == "OK_PXZ_EXEC":
        logging.info("INFO: Pixyz already generated result files, will exit with success...")
        exit(0)


# List of supported output file extensions
outputFileExt = args.outputFileExt
supported_file_extensions = ["jpg", "png", "webp"]
if outputFileExt not in supported_file_extensions:
    logging.info("Unsupported output file extension (will use the default 'png' value): " + outputFileExt)
    outputFileExt = "png"
else:
    logging.info("Using the following output file extension: " + outputFileExt)

# List of supported views type
supported_views_formats = ["front", "back", "left", "right", "top", "bottom", "persFrontLeftTop"]

viewsListArray_raw = args.views.split(" ") if args.views != "" else []

viewsListArray_filtered = []
nb_found_views = 0
for view in viewsListArray_raw:
    if view in supported_views_formats:
        logging.info("Adding the following view in the thumnbail generation view list: " + view)
        viewsListArray_filtered.append(view)
        nb_found_views = nb_found_views + 1
    else:
        logging.info("Following requested view is not supported: " + view)

# If no compatible views found and no turntable, exit program
turntableNbFrames = args.turntableNbFrames
if (nb_found_views == 0 and turntableNbFrames == 0):
    logging.info(
        "No compatible views were detected and no turntable requested, exiting the program: " + viewsListArray_raw)
    exit(1)

thumbnailDimensionArray = [1024, 1024]  # Default thumbnail dimension
baseOutputFolder = "/workspace/out/"  # Default base for output folder

# Validate resolution entry
argsResolution = args.resolution.split(" ")
if len(argsResolution) == 2:
    if int(argsResolution[0]) < 128:
        logging.info(
            f"Requested resolution width {argsResolution[0]} cannot be smaller than 128, will adjust width to the minimum value of 128")
        argsResolution[0] = 128
    if int(argsResolution[1]) < 128:
        logging.info(
            f"Requested resolution height {argsResolution[1]} cannot be smaller than 128, will adjust height to the minimum value of 128")
        argsResolution[1] = 128

    thumbnailDimensionArray = [argsResolution[0], argsResolution[1]]
    logging.info(f"Will use this thumbnail resolution : {thumbnailDimensionArray[0]} x {thumbnailDimensionArray[1]}")
else:
    logging.info(
        f"User provided an invalid custom thumbnail resolution: {args.resolution} ; will use default value of 3840 x 2160 instead")

# Validate envLightRotation entry
envLightRotation = args.envLightRotation
if envLightRotation > 360 or envLightRotation < 0:
    logging.info(
        f"Requested environment map rotation value {envLightRotation} cannot be smaller than 0 or greater than 360, will adjust the value to the default value of 0")
    envLightRotation = 81

# Validate the background color (if any)
backgroundColorRGBA_ARGS = args.backgroundColorRGBA
backgroundColorRGBA = []
pattern = re.compile(
    r'^\s*(0(\.\d+)?|1(\.0+)?|0?\.\d+|1\.0*)\s+(0(\.\d+)?|1(\.0+)?|0?\.\d+|1\.0*)\s+(0(\.\d+)?|1(\.0+)?|0?\.\d+|1\.0*)\s+(0(\.\d+)?|1(\.0+)?|0?\.\d+|1\.0*)\s*$')
if pattern.match(backgroundColorRGBA_ARGS) is None:
    if backgroundColorRGBA_ARGS != "":
        logging.info(
            f"User provided an invalid background color: {backgroundColorRGBA_ARGS} ; will not use a background color")
else:
    backgroundColorRGBA = [float(component) for component in
                           backgroundColorRGBA_ARGS.split()] if backgroundColorRGBA_ARGS else []
    logging.info(f"User requested to use a background color: {backgroundColorRGBA_ARGS}")

# Assign arguments to local variables
useEnvLight = args.useEnvLight
inputFolder = args.inputFolder
outputFolder = unquote(args.outputFolder)
progressFileName = os.getenv("ARGO_PROGRESS_FILE",
                             "/tmp/progress") if args.progressFileName == "" else args.progressFileName
inputFileList = args.inputFileList
turntableSaveAsIndividualImages = args.turntableSaveAsIndividualImages
turntableSaveAsImageStripe = args.turntableSaveAsImageStripe
turntableSaveAsAnimation = args.turntableSaveAsAnimation
customEnvLight = unquote(args.customEnvLight)
outputPrefix = args.outputPrefix
outputSuffix = args.outputSuffix
forceConvertZUpToYUp = args.forceConvertZUpToYUp

inputFileListArray = args.inputFileList.split(" ") if args.inputFileList != "" else []

# Global variables
quality = 2  # Medium tesselation quality (default)
totalNbSteps = 6  # Base number step for progression report (importFile, repairCAD, tesselate, createViewer, addGPUScene, envMap)
# Add step if turntable is requested
if turntableNbFrames > 0:
    totalNbSteps += 1
# Add step for each view requested
totalNbSteps += nb_found_views

default_env_map_file = "media/env_map.hdr"  # Default environment map file


# Only initialize PIXYZ if it is not initialized yet e.g. local run (done automatically on the docker image)
# A valid PixyzSDK licence is needed for this
if pxz.get_current_session() == None:
    pxz.initialize()
    # Set local  base folder for output
    baseOutputFolder = "./io/out/"


print(pxz.core.getVersion())
# Enable verbose on console
core.addConsoleVerbose(pxz.core.Verbose.INFO)
core.configureInterfaceLogger(True, True, True)

# Assign the progress callback function to Pixyz Engine
core.addProgressChangedCallback(progressCallback)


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
            logging.info(
                "ERROR: could not find the following requested file: " + inputFolder + os.path.sep + unquote(file))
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

rotationCenterOcc = scene.createOccurrence("ScreenshotRotation Center", scene.getRoot())
mainOccurrenceImportedFiles = scene.createOccurrence("main occurrence of imported files", rotationCenterOcc)
occurrencesImported = pxz.io.importFiles(compatible_file_list)
for occ in occurrencesImported:
    scene.setParent(occ, mainOccurrenceImportedFiles)

incrementGlobalProgress()

# Apply Z-Up to Y-Up correction if necessary
if forceConvertZUpToYUp == "1":
    pxz.core.setProperty(pxz.scene.getRoot(), "Transform", str(pxz.geom.ZupToYupMatrix4))

algo.deleteLines(occurrencesImported)

# Repair the BRep with a tolerance based on the model size (count as 1 step in the progress)
aabb = pxz.scene.getAABB(occurrencesImported)
tolerance = 0.1
ratio = 0.0002
diagLength = math.sqrt(
    ((aabb.high.x - aabb.low.x) * (aabb.high.x - aabb.low.x))
    + ((aabb.high.y - aabb.low.y) * (aabb.high.y - aabb.low.y))
    + ((aabb.high.z - aabb.low.z) * (aabb.high.z - aabb.low.z))
)
ratioCompute = diagLength * ratio
tolerance = min(ratioCompute, tolerance)
pxz.algo.repairCAD(occurrencesImported, tolerance, False)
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
    True,
    pxz.algo.UVGenerationMode.NoUV,
    1,
    0.000000000000,
    False,
    False,
    False,
    False,
)
incrementGlobalProgress()


# Size normalisation + Recenter
sizeX = aabb.high.x - aabb.low.x
sizeY = aabb.high.y - aabb.low.y
sizeZ = aabb.high.z - aabb.low.z
sizeMax = max(sizeX, sizeY, sizeZ)

scaleFactor = 1000/sizeMax

matrix = scene.getLocalMatrix(mainOccurrenceImportedFiles)
trs = geom.toTRS(matrix)
trs[2].x = trs[2].x * scaleFactor
trs[2].y = trs[2].y * scaleFactor
trs[2].z = trs[2].z * scaleFactor
matrix = geom.fromTRS(trs[0], trs[1], trs[2])
scene.setLocalMatrix(mainOccurrenceImportedFiles, matrix)


aabb = scene.getAABB([mainOccurrenceImportedFiles])
centerX = (aabb.high.x + aabb.low.x ) / 2
centerY = (aabb.high.y + aabb.low.y ) / 2
centerZ = (aabb.high.z + aabb.low.z ) / 2

localTranslate(mainOccurrenceImportedFiles, geom.Point3(-centerX, -centerY, -centerZ))
# scene.movePivotPointToOccurrenceCenter([mainOccurrenceImportedFiles], applyToChildren=True)
incrementGlobalProgress()

# Create viewer (count as 1 step in the progress)
majorPixyzVersion, minorPixyzVersion = pxz.core.getVersion().split(".")[0:2]
pixyzVersion = float(majorPixyzVersion) + float(minorPixyzVersion) / 10
if pixyzVersion < 2024.2:
    # The paramter deferred has been removed since 2024.2, but for prior version we force the forward pipeline
    viewer = pxz.view.createViewer(int(thumbnailDimensionArray[0]), int(thumbnailDimensionArray[1]), deferred=False)
else:
    viewer = pxz.view.createViewer(int(thumbnailDimensionArray[0]), int(thumbnailDimensionArray[1]))


# Add GPU Scene (count as 1 step in the progress)
gpuScene = pxz.view.createGPUScene([pxz.scene.getRoot()])
pxz.view.addGPUScene(gpuScene, viewer)

fov = math.radians(25)
near = 100
far = 10000
aspect = float(thumbnailDimensionArray[0]) / float(thumbnailDimensionArray[1])
tanFov = math.tan(fov*0.5)
f = 1/tanFov
projMatManual = [[f/aspect, 0.0, 0.0, 0.0], [0.0, f, 0.0, 0.0], [0.0, 0.0, (far + near) / (near - far), (2.0 * far * near) / (near - far)], [0.0, 0.0, -1.0, 0.0]]

clipVect2 = pxz.geom.Point2(1000, 7000)
viewMat = geom.fromTRS(pxz.geom.Point3(0, -0, -3300), pxz.geom.Point3(0,0,0), pxz.geom.Point3(1.0, 1.0, 1.0))
pxz.view.setViewerMatrices([viewMat], [projMatManual], clipVect2, viewer)
incrementGlobalProgress()

# Process the environment map parameters (count as 1 step in the progress)
if useEnvLight == "1":
    # Set the environment map rotation (if specified OR different from default value of 0)
    if envLightRotation != 0:
        pxz.view.setViewerProperty("CubemapRotation", f"[{envLightRotation}, 0, 360]", viewer)

    if customEnvLight != "":
        if os.path.exists(inputFolder + os.path.sep + customEnvLight):
            logging.info(
                f"Environment map file found in the user dataset: {customEnvLight}, will use the file for scene lighting")
            pxz.view.setViewerProperty("Environment", inputFolder + os.path.sep + customEnvLight, viewer)
        else:
            logging.info(
                f"User requested environment map file '{inputFolder + os.path.sep + customEnvLight}' has not been found in the dataset, will use scene default lighting")
    else:
        if os.path.exists(default_env_map_file):
            logging.info("User requested to use the default environment map for the scene lighting")
            pxz.view.setViewerProperty("Environment", default_env_map_file, viewer)
        else:
            logging.info(
                f"Default environment map requested but local file could not be found: {default_env_map_file} (will use scene default lighting)")
else:
    logging.info(f"No environment map requested, we will use scene default lighting")

#
# pxz.view.setViewerProperty("Environment", default_env_map_file, viewer)
# pxz.view.setViewerProperty("CubemapRotation", "[80, 0, 360]", viewer)
pxz.view.setViewerProperty("EnableToneMaping", "True", viewer)
pxz.view.setViewerProperty("Exposure", "0.425", viewer)
pxz.view.setViewerProperty("UseFXAA", "True", viewer)
pxz.view.setViewerProperty("UseSSAO", "True", viewer)
pxz.view.setViewerProperty("ShowBackground", "False", viewer)
pxz.view.setViewerProperty("ShowLines", "False", viewer)
pxz.view.setViewerProperty("ShowEdges", "False", viewer)
pxz.view.setViewerProperty("ShowPatches", "False", viewer)
pxz.view.setViewerProperty("OcclusionCullingEnabled", "False", viewer)


root = scene.getRoot()
# keyLight = scene.createLight("Key", scene.LightType.SpotLight, core.Color(1, 0.995, 0.97), 800, 800, root)
keyLight = scene.createLight("Key", scene.LightType.SpotLight, core.Color(1, 1, 1), 140, 1500, root)
scene.setLocalMatrix(keyLight,  [[0.8582102060317993, 0.25799161195755005, -0.4437514543533325, -1591.81298828125], [0.015373120084404945, 0.8512031435966492, 0.5246109962463379, 1582.6934814453125], [0.5130677223205566, -0.457048237323761, 0.7265455722808838, 2548.51611328125], [0.0, 0.0, 0.0, 1.0]])

# rimLight = scene.createLight("Rim", scene.LightType.SpotLight, core.Color(1, 0.995, 0.97), 180, 1000, root)
rimLight = scene.createLight("Rim", scene.LightType.SpotLight, core.Color(1, 1, 1), 55, 2000, root)
scene.setLocalMatrix(rimLight,   [[0.8582102060317993, 0.25799161195755005, -0.4437514543533325, -1591.81298828125], [0.015373120084404945, 0.8512031435966492, 0.5246109962463379, 1582.6934814453125], [0.5130677223205566, -0.457048237323761, 0.7265455722808838, 2548.51611328125], [0.0, 0.0, 0.0, 1.0]])

# fillLight = scene.createLight("Fill", scene.LightType.SpotLight, core.Color(1, 0.995, 0.97), 100, 1000, root)
fillLight = scene.createLight("Fill", scene.LightType.SpotLight, core.Color(1, 1, 1), 33, 1500, root)
scene.setLocalMatrix(fillLight,  [[0.8582102060317993, 0.25799161195755005, -0.4437514543533325, -1591.81298828125], [0.015373120084404945, 0.8512031435966492, 0.5246109962463379, 1582.6934814453125], [0.5130677223205566, -0.457048237323761, 0.7265455722808838, 2548.51611328125], [0.0, 0.0, 0.0, 1.0]])

# Set viewer background color (if any)
if len(backgroundColorRGBA) > 0:
    bg_color_float_string = '[' + ', '.join(map(str, backgroundColorRGBA)) + ']'
    pxz.view.setViewerProperty("BackgroundColor", bg_color_float_string, viewer)

incrementGlobalProgress()

outputFolderPath = os.path.normpath(os.path.join(baseOutputFolder, outputFolder))

# Create export folder if not exist
if not (os.path.exists(outputFolderPath)):
    os.makedirs(outputFolderPath)


# IF REQUIRED: Create the different thumbnail views (each count as 1 step in the progress)
if "front" in viewsListArray_filtered:
    thumbnailScreenshot("front", rotationCenterOcc, 0, 0, 0)

if "back" in viewsListArray_filtered:
    thumbnailScreenshot("back", rotationCenterOcc, 0, 180, 0)

if "right" in viewsListArray_filtered:
    thumbnailScreenshot("right", rotationCenterOcc, 0, -90, 0)

if "left" in viewsListArray_filtered:
    thumbnailScreenshot("left", rotationCenterOcc, 0,  90, 0)

if "top" in viewsListArray_filtered:
    thumbnailScreenshot("top", rotationCenterOcc, 90, 0, 0)

if "bottom" in viewsListArray_filtered:
    thumbnailScreenshot("bottom", rotationCenterOcc, -90, 0, 0)

if "persFrontLeftTop" in viewsListArray_filtered:
    thumbnailScreenshot("persFrontLeftTop", rotationCenterOcc, 25, -25, -10)

# Check if we need to generate the turntable images
if turntableNbFrames > 0:
    # Generate angles evenly spaced around the circle
    angle_increment = 2 * math.pi / turntableNbFrames
    theta = [i * angle_increment for i in range(turntableNbFrames)]

    turntable_frame_imgs = []
    turntable_frame_files = []

    for i in range(turntableNbFrames):
        x = math.cos(theta[i])
        y = 0
        z = math.sin(theta[i])
        # Prepare the filename numbering (appending a 0 on i < turntableNbFrames)
        # https://resources.turbosquid.com/turbosquid/product-page/creating-turntables/#:~:text=You%20must%20sequentially%20number%20your,%5D%5Bnumber%20starting%20at%2000%5D.
        if i < turntableNbFrames:
            number_str = "0" + str(i)
        else:
            number_str = str(i)

        destination = os.path.join( outputFolderPath, outputPrefix + "_turntable-" + number_str + (
            ("_" + outputSuffix) if outputSuffix != "" else "") + ".png")
        logging.info(f"Output thumbnail file: {destination}")
        pxz.view.fitCamera(pxz.geom.Point3(x, -0.5, z), pxz.view.CameraType.Perspective, 25, viewer=viewer)
        pxz.view.takeScreenshot(destination, viewer)

        # Keep individual file reference in an array for later use (if needed)
        if turntableSaveAsAnimation == "1" or turntableSaveAsImageStripe == "1":
            frame = Image.open(destination)
            turntable_frame_imgs.append(frame)
            turntable_frame_files.append(destination)

    # IF REQUESTED: Generate a Webp animation from the turntable images
    if turntableSaveAsAnimation == "1":
        logging.info(f"Will create a Webp animation from the turntable images.")
        destination_anim =  os.path.join(outputFolderPath, outputPrefix + "_turntable_animation" + (
            ("_" + outputSuffix) if outputSuffix != "" else "") + ".webp")
        # Open the first frame to get the dimensions
        first_frame = turntable_frame_imgs[0]
        width, height = first_frame.size
        turntable_frame_imgs[0].save(destination_anim, save_all=True, append_images=turntable_frame_imgs[1:],
                                     optimize=True, duration=200, loop=0)
        logging.info(f"Finished generating Turntable Webp animation: {destination_anim}")

    # IF REQUESTED: Generate a large stripe image from the turntable images
    if turntableSaveAsImageStripe == "1":
        logging.info(f"Will create a large image stripe from the turntable images.")
        total_width = sum(img.width for img in turntable_frame_imgs)

        # Create a new blank image with the combined size
        combined_image = Image.new("RGBA", (total_width, int(thumbnailDimensionArray[1])))

        # Paste each image side by side on the blank image
        x_offset = 0
        for img in turntable_frame_imgs:
            combined_image.paste(img, (x_offset, 0))
            x_offset += img.width

        destination_stripe = os.path.join(outputFolderPath, outputPrefix + "_turntable_stripe" + (
            ("_" + outputSuffix) if outputSuffix != "" else "") + ".png")
        combined_image.save(destination_stripe, format="PNG")
        logging.info(f"Finished generating Turntable large stripe image : {destination_stripe}")

    # Delete individual files if option was set to false (0)
    if turntableSaveAsIndividualImages == "0":
        logging.info(f"Individual image files were not requested, removing them from the output folder")
        for file_path in turntable_frame_files:
            try:
                os.remove(file_path)
                logging.info(f"File {file_path} deleted successfully.")
            except OSError as e:
                logging.info(f"Error deleting {file_path}: {e}")
    else:
        if outputFileExt == "webp":
            logging.info(
                f"Individual image files in webp format were requested, converting Pixyz generated images in Webp.")
            for file_path in turntable_frame_files:
                im = Image.open(file_path)
                im.save(file_path[:-3] + "webp", "webp", lossless=True)
                try:
                    os.remove(file_path)
                    logging.info(f"File {file_path} deleted successfully.")
                except OSError as e:
                    logging.info(f"Error deleting {file_path}: {e}")
                logging.info(f"File {file_path} converted to Webp successfully.")

    incrementGlobalProgress()

# Release the viewer/GPUScene to avoid memory leak
pxz.view.destroyViewer(viewer)
pxz.view.destroyGPUScene(gpuScene)

# Destroy PXZ view context
pxz.view.destroyContext()

# set progress to 100% since in case calculation error
progressFile = open(progressFileName, "w")
progressFile.write("100/100")
progressFile.close()

# get the end time
end_time = time.time()

# get the execution time
elapsed_time = end_time - start_time
logging.info("Built-in Thumbnail Generator - Execution time: %.2f seconds", elapsed_time)

# core.save(os.path.join(outputFolderPath, "save.pxz"))

# Write a file to notify execution reached the end of this code 
# (useful to exit gracefully using entrypoint check even if Pixyz Core Dump is generated at execution unload of memory)
logging.info("INFO: Writing file to notify code reached the end of execution correctly...")
with open("/workspace/pixyz_exec_status", "w") as f:
    f.write("OK_PXZ_EXEC")
    f.close()

exit(0)
