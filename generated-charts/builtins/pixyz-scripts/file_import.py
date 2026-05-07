import argparse
import math
import os
import logging
import time
import pxz

logging.basicConfig(level=logging.INFO)
logging.info("File Import - Execution started...")

# Definition of the EXIT function
def terminate_exec(progress_file_name, start_time):
    # set progress to 100% since exportSceneToReflect doesn't support the callback
    progressFile = open(progress_file_name, "w")
    progressFile.write("100/100")
    progressFile.close()

    # get the end time
    end_time = time.time()
    # get the execution time
    elapsed_time = end_time - start_time
    logging.info("File Import - Execution time: %.2f seconds", elapsed_time)

    exit(0)


# get the start time
start_time = time.time()

tessellationPresets = [
    # MaxSag, SagRatio
    [0.01, 0.0001],  # Very High
    [0.1, 0.0002],  # High
    [0.2, 0.0003],  # Medium
    [1, 0.001],  # Low
]

cmdLineParser = argparse.ArgumentParser()

cmdLineParser.add_argument(
    "inputFilePath",
    type=str,
    nargs="+",
    help="the file to import",
)

cmdLineParser.add_argument(
    "--outputFile",
    dest="outputFile",
    default="/workspace/out/export/out.pxz",
    type=str,
    help="the path for the exported pxz file ",
)

# Execute the parse_args() method
args = cmdLineParser.parse_args()

# Concatenate args to support filenames with spaces
inputPath = " ".join(args.inputFilePath)

quality = 2  # Medium tesselation quality (default)

totalNbSteps = 10.0  # Maximum number of steps

progressFileName = os.getenv("ARGO_PROGRESS_FILE", "/tmp/progress")
progressPercent = 0
stepPercent = 1.0 / totalNbSteps

# Enable verbose on console
pxz.core.addConsoleVerbose(pxz.core.Verbose.INFO)
pxz.core.configureInterfaceLogger(True, True, True)

# Don't import animations
pxz.core.setModuleProperty("IO", "ImportAnimations", "False")

# import input file (step 1)
pxz.io.importScene(inputPath)
progressPercent += stepPercent

# Delete free vertices and free lines (step 2 and 3)
pxz.algo.deleteFreeVertices([pxz.scene.getRoot()])
progressPercent += stepPercent
pxz.algo.deleteLines([pxz.scene.getRoot()])
progressPercent += stepPercent

# Optimize materials (step 4)
pxz.scene.cleanUnusedMaterials(True)
pxz.scene.mergeImages()
pxz.scene.mergeMaterials()
pxz.material.makeMaterialNamesUnique()
progressPercent += stepPercent

# Delete empty nodes (step 5)
pxz.scene.deleteEmptyOccurrences(pxz.scene.getRoot())
progressPercent += stepPercent

# Repair the BRep with a tolerance based on the model size (step 6)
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
# print("Computed Repair CAD tolerance: " + str(tolerance))
pxz.algo.repairCAD([pxz.scene.getRoot()], tolerance, False)
progressPercent += stepPercent

# Tessellate to convert BRep data to polygons (step 7)
pxz.algo.tessellateRelativelyToAABB(
    [pxz.scene.getRoot()],
    tessellationPresets[quality][0],
    tessellationPresets[quality][1],
    -1,
    -1,
    True,
    0,
    1,
    0.000000000000,
    False,
    False,
    False,
    False,
)
progressPercent += stepPercent

# Detect and remove duplicated parts (former step 8 and 9)
# duplicated = pxz.scene.getDuplicatedParts(pxz.scene.getRoot())
# progressPercent += stepPercent
# pxz.scene.deleteOccurrences(duplicated)
# progressPercent += stepPercent

# Repair the Meshes with a tolerance based on the model size (step 8)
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
# print("Computed Repair Mesh tolerance: " + str(tolerance))
pxz.algo.repairMesh([pxz.scene.getRoot()], tolerance, False, False)
progressPercent += stepPercent

# Create normals if necessary (step 9)
pxz.algo.createNormals([pxz.scene.getRoot()], 45, False, True)
progressPercent += stepPercent

# Remove symmetry matrices
pxz.scene.removeSymmetryMatrices()

os.makedirs(os.path.dirname(args.outputFile), exist_ok=True)

# Log polygon count and vertex count
logging.info("Polygon count: " + str(pxz.scene.getPolygonCount([pxz.scene.getRoot()])))
logging.info("Vertex count: " + str(pxz.scene.getVertexCount([pxz.scene.getRoot()])))

# Export to pxz (step 10)

exportFile = args.outputFile

try:
    pxz.core.save(exportFile)
except Exception as e:
    logging.error(f"Failed to save Pixyz file: {e}")

# Verify if the PXZ file has been produced
success = os.path.exists(args.outputFile)

if not success:
    logging.info("WARNING: No PXZ file has been produced...")
    with open("/tmp/import_status", "w") as f:
        f.write("NO_PXZ_FILE")
    terminate_exec(progressFileName, start_time)
else:
    logging.info("INFO: PXZ file has been produced...")
    with open("/tmp/import_status", "w") as f:
        f.write("OK_PXZ_FILE")
        f.close()

# Call the EXIT function
terminate_exec(progressFileName, start_time)