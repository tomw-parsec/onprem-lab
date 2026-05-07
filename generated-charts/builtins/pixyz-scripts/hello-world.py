# import glob
import pxz

if pxz.get_current_session() == None:
        pxz.initialize()

pxz.core.addConsoleVerbose(pxz.core.Verbose.INFO)
pxz.core.configureInterfaceLogger(True, True, True)

# # Configure license server
# pxz.core.configureLicenseServer("10.0.133.179", 27000, True)

# print(glob.glob("/usr/share/PixyzSDK/licenses/*.lic"))

# with open('/usr/share/PixyzSDK/licenses/pixyz.lic', 'r') as f:
#     print(f.read())

# # Require tokens
# tokens = pxz.core.listTokens()

# for token in tokens:
# 	pxz.core.needToken(token)
	
pxz.io.importFiles([])