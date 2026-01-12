import os
import pathlib
import pickle
from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, wait
from datetime import datetime, timedelta
from functools import wraps, lru_cache
import traceback

import jinja2
import logging
import sys
from pathlib import Path

import math
import time
import tempfile

try:
    import itkdb
except Exception as e:
    print('\n\nError : itkdb module is not loaded.  Try Unix >> module load itkdb and re-run the code.\n\n')
    exit(1)

try:
    from py_verible_parser import project_verilog_parser
except Exception as e:
    print("\n\nError : py_verible_parser module is not loaded.  Try Unix >> module load py_verible_parser and re-run code.\n\n")
    exit(1)


def title():
    title = """
  ______  __  .______      .______    __    __       _______.    __        ______     _______  __    ______                            
 /      ||  | |   _  \     |   _  \  |  |  |  | 	/		|	|  |	  /  __  \   /  _____||  |  /	   |						   
|  ,----'|  | |  |_)  |    |  |_)  | |  |  |  |    |   (----`	|  |	 |  |  |  | |  |  __  |  | |  ,----'						   
|  |     |  | |      /     |      /  |  |  |  | 	\	\		|  |	 |  |  |  | |  | |_ | |  | |  | 							   
|  `----.|  | |  |\  \----.|  |\  \  |  `--'  | .----)   |  	|  `----.|  `--'  | |  |__| | |  | |  `----.						   
 \______||__| | _| `._____|| _| \__\ |_______/  \_______/		|_______| \______/   \______| |__|  \______|						   

     _______.____    ____     __  .___  ___. .______     ______   .______     .___________.   .___________.  ______     ______    __      
    /       |\   \  /   /    |  | |   \/   | |   _  \   /  __  \  |   _  \    |           |   |           | /  __  \   /  __  \  |  |     
   |   (----` \   \/   /     |  | |  \  /  | |  |_)  | |  |  |  | |  |_)  |   `---|  |----`   `---|  |----`|  |  |  | |  |  |  | |  |     
    \   \      \      /      |  | |  |\/|  | |   ___/  |  |  |  | |      /        |  |            |  |     |  |  |  | |  |  |  | |  |     
.----)   |      \    /       |  | |  |  |  | |  |      |  `--'  | |  |\  \----.   |  |            |  |     |  `--'  | |  `--'  | |  `----.
|_______/        \__/        |__| |__|  |__| | _|       \______/  | _| `._____|   |__|            |__|      \______/   \______/  |_______|
    """
    logger.info(title + '\n'*2)


def done():
    done = '''
 _______   ______   .__   __.  _______ 
|       \ /  __  \  |  \ |  | |   ____|
|  .--.  |  |  |  | |   \|  | |  |__   
|  |  |  |  |  |  | |  . `  | |   __|  
|  '--'  |  `--'  | |  |\   | |  |____ 
|_______/ \______/  |__| \__| |_______|                                         
    '''
    logger.info(done)


def getLogFileName():
    now = datetime.now()
    timeStr = now.strftime("%H%M%S_%d%b%Y")
    fileName = sys.argv[0]
    name = Path(fileName).stem
    logDir = f'{os.getcwd()}/svImportLogs'
    if not os.path.exists(logDir):
        os.makedirs(logDir)
    # logFile = f'{os.getcwd()}/log/{name}_{timeStr}.log'
    logFile = f'{logDir}/{name}.log'
    return logFile


logFile = getLogFileName()


if os.path.exists(logFile):
    print(f'Deleting existing log file {logFile}')
    os.remove(logFile)

# print(f'stdout {sys.stdout}')


class StreamToLogger(object):
    def __init__(self, logger, log_level=logging.INFO):
        self.logger = logger
        self.log_level = log_level
        self.linebuf = ''

    def write(self, buf):
        for line in buf.rstrip().splitlines():
            self.logger.log(self.log_level, line.rstrip())

    def flush(self):
        pass


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s : %(message)s',
    handlers=[
        logging.FileHandler(logFile),
        logging.StreamHandler(),
    ]
)

# Create a logger
logger = logging.getLogger(__name__)

logger.info(f'Writing log file to {logFile}')

sys.stdout = StreamToLogger(logging.getLogger(__name__), logging.INFO)
sys.stderr = StreamToLogger(logging.getLogger(__name__), logging.ERROR)

def startTimer():
    return datetime.now()


def getTimeDelta(start):
    stop = datetime.now()
    delta = stop - start
    deltaStr = timedelta(seconds=delta.total_seconds())
    return deltaStr


def getTimeDeltaString(start):
    deltaStr = str(getTimeDelta(start))
    return deltaStr


def writeTimerMsg(msg, start):
    timerMsg = getTimeDeltaString(start)
    logger.info(f'{msg} : {timerMsg}')


def timing(f):
    @wraps(f)
    def wrap(*args, **kw):
        start = startTimer()
        result = f(*args, **kw)
        msg = getTimeDelta(start)        
        return result, msg
    return wrap    


def getSVFiles(SRC_DIR):
    # Step 1: Process all Verilog files
    for filename in os.listdir(SRC_DIR):
        if filename.endswith(".v") or filename.endswith(".sv"):
            filepath = os.path.join(SRC_DIR, filename)

    filePaths = [os.path.join(SRC_DIR, filename) for filename in os.listdir(SRC_DIR) if filename.endswith(".v") or filename.endswith(".sv")]
    return filePaths


def checkForFutureError(futures):
    flag = False
    for future in futures:
        try:
            future.result()
        except Exception as e:
            flag = True
            logger.error(f'{e}\n{traceback.print_exception(type(e), e, e.__traceback__)}')
            

    if flag:
        exit(1)


def buildGraphOrder(module, modules, graphLevels, undefined, level=1):
    for dep in getattr(modules[module], 'instanceCells', set()):
        if dep in undefined:
            continue
        graphLevels[dep].add(level)
        buildGraphOrder(dep, modules, graphLevels, undefined, level+1)


def buildHierOrder(allUndefinedInstances, modules, topModule, undefined):
    graphLevels = defaultdict(set)
    graphLevels[topModule].add(0)
    [graphLevels[module].add(9_999_999) for module in allUndefinedInstances]
    buildGraphOrder(topModule, modules, graphLevels, undefined)
    buildOrder = defaultdict(set)
    [buildOrder[max(values)].add(modules[module]) for module, values in graphLevels.items()]
    return buildOrder


def getInstCellSet(modules):
    instCellSet = set()

    for module in modules.values():
        instCellSet.update( getattr(module, 'instanceCells', set()) )

    return instCellSet


def printModuleInfo(topModule, undefined):
    logger.info(f'Top Level Modules: {topModule}\n')
    logger.info(f'Undefined Modules')
    logger.info('------------------')
    length = len(f'{len(undefined) + 1}') + 1
    for cnt, module in enumerate(sorted(undefined), 1):
        msg = f'{cnt:{length}d} : {module}'
        if cnt == len(undefined):
            msg += '\n'
        logger.info(msg)

def getTopModule(args, modules, instCellSet):
    topModule = modules.keys() - instCellSet
    length = len(topModule)
    if length == 0:
        logger.error('No Top Level Module Found')
        exit(1)
    elif length == 1:
        topModule = topModule.pop()
    else:
        if args.top_level_module:
            if args.top_level_module in topModule:
                topModule = args.top_level_module
            else:
                logger.info(f'Multiple modules detected: {", ".join(topModule)}')
    return topModule


def getUndefinedModules(modules, instCellSet):
    return instCellSet - modules.keys()


def getCellsWithAllInstancesUndefined(modules, undefined):
    result = [moduleName for moduleName, module in modules.items() if not (module.instanceCells - undefined)]
    return result

@timing
def buildOrder(args, svParsed):    

    instCellSet = getInstCellSet(svParsed.modules)

    topModule = getTopModule(args, svParsed.modules, instCellSet)

    # topModule_Parsed = svParsed.topModule()
    # topModuleNamed = ','.join([i.name for i in topModule_Parsed])
    # logger.info(f'Top Level Module: {topModule} / {topModuleNamed} {topModule == topModuleNamed}\n')

    undefined = getUndefinedModules(svParsed.modules, instCellSet)

    # undefined_Parsed = svParsed.undefinedCells()

    # logger.info(f'Undefined Modules: {undefined == undefined_Parsed}')

    allUndefinedInstances = getCellsWithAllInstancesUndefined(svParsed.modules, undefined)

    # allUndefinedInstances_Parsed = svParsed.undefinedInstanceCells()

    # logger.info(f'All Instances Undefined Modules: {set(allUndefinedInstances) == {i.name for i in allUndefinedInstances_Parsed} }\n')

    build_order = buildHierOrder(allUndefinedInstances, svParsed.modules, topModule, undefined)

    # build_order_Parsed = svParsed.buildOrder()

    # if sum([len(build_order[key]) for key in build_order.keys()]) != len(svParsed.modules):
    #     logger.info('Something went wrong')

    printModuleInfo(topModule, undefined)

    args.undefined = undefined

    return build_order


class Cadence:
    def __init__(self, lib, cell, view, mode='r', libraryList=None):
        self.cvId = None
        self.lib = lib
        self.cell = cell
        self.view = view
        self.mode = mode
        self.libraryList = libraryList

    def __bool__(self):
        return self.cvId is not None

    def getViewType(self):
        if self.view == 'schematic':
            return 'schematic'

    def __enter__(self):
        viewType = self.getViewType()
        timer = startTimer()
        self.cvId = itkdb.dbOpenCellViewByType(self.lib, self.cell, self.view, viewType, 'w')
        logger.debug(f'Openeing Cadence View {self.lib} / {self.cell} / {self.view} took {getTimeDeltaString(timer)}')
        if self.cvId:
            return self
        else:
            logger.error(f'Schematic for Module {self.lib} / {self.cell} / {self.view} could not be created')
            exit(1)

    def __exit__(self, exc_type, exc_val, exc_tb):
        timer = startTimer()
        if self.cvId:
            self.cvId.check()
            self.cvId.setConnCurrent()
            self.cvId.save()
            self.cvId.close()
        logger.debug(f'Closing Cadence View {self.lib} / {self.cell} / {self.view} took {getTimeDeltaString(timer)}')

    def snapToGrid(self, coord):
        grid = (1.0 / self.cvId.DBUPerUU()) * 10
        result = round(coord / grid) * grid
        return result

    def inputPin(self, netName, x=0.0, y=0.0, wireLength=0.0, fontHeight=10):
        x = self.snapToGrid(x)
        y = self.snapToGrid(y)
        logger.debug(f'Placing Input Pin {netName} at ({x}, {y}')
        pin = self.cvId.inputPin(netName, x, y, wireLength)
        return pin

    def outputPin(self, netName, x=0.0, y=0.0, wireLength=0.0, fontHeight=10):
        x = self.snapToGrid(x)
        y = self.snapToGrid(y)
        logger.debug(f'Placing Output Pin {netName} at ({x}, {y}')
        pin = self.cvId.outputPin(netName, x, y, wireLength)
        return pin

    def inoutPin(self, netName, x=0.0, y=0.0, wireLength=0.0, fontHeight=10):
        x = self.snapToGrid(x)
        y = self.snapToGrid(y)
        logger.debug(f'Placing Inout Pin {netName} at ({x}, {y}')
        pin = self.cvId.inoutPin(netName, x, y, wireLength)
        return pin

    def createInst(self, lib, cell, view, instName=None, orient=None, x=0.0, y=0.0, cnt=1):
        x = self.snapToGrid(x)
        y = self.snapToGrid(y)
        logger.debug(f'Placing Instance {lib} / {cell} / {view} at ({x}, {y}')
        instId = self.cvId.createInst(lib, cell, view, instName, orient, x, y, cnt)
        return instId

    def terms(self):
        return self.cvId.terms()

    def instances(self):
        return self.cvId.instances()

    @staticmethod
    def deleteCellView(lib, cell, view, cnt=0, limit=10):
        # view = self.args.schView
        lcv = f'{lib} / {cell} / {view}'

        if cnt > limit:
            logger.error(f'Deleting Try Limit Reached {limit} - Close the data inside of virtuoso and re-run tool')
            return False

        logger.info(f'Trying to Deleting {lcv}')
        ddId = itkdb.ddGetObj(lib, cell, view)
        if ddId:
            writePath = itkdb.ddGetObjWritePath(ddId)

            lockId = itkdb.ddLockPath(writePath)
            itkdb.ddLockFree(lockId)

            logger.info(f'\tDeleting Cell View {lcv}')
            isDeleted = itkdb.ddDeleteObj(ddId)
            if not isDeleted:
                logger.info(f"Try Deleting Cell View again {lcv}")
                result = Cadence.deleteCellView(lib, cell, view, cnt=cnt+1, limit=limit)
                return result
            return True
        else:
            logger.info(f'No Views Found {lcv}')
            return False

    @lru_cache(maxsize=None)
    def findLibraryWithCell(self, cellName):
        # start = startTimer()
        libraryList = self.libraryList or itkdb.getLibraries()
        result = [lib for lib in libraryList if itkdb.ddGetObj(lib, cellName)]
        # writeTimerMsg(f'Finding Library for {",".join(result)} / {cellName} took', start)
        return result

@timing
def buildPorts(module, cvId, x=0, y=0, wireLength=0.5, portDistance=0.5):
    inputList = sorted(port.name for port in module.ports.values() if port.direction == 'input')
    outputList = sorted(port.name for port in module.ports.values() if port.direction == 'output')
    inoutList = sorted(port.name for port in module.ports.values() if port.direction == 'inout')

    for portName in inputList:
        cvId.inputPin(portName, x, y, wireLength=wireLength)
        y -= portDistance
    for portName in outputList:
        cvId.outputPin(portName, x, y, wireLength=wireLength)
        y -= portDistance
    for portName in inoutList:
        cvId.inoutPin(portName, x, y, wireLength=wireLength)
        y -= portDistance

@timing
def buildAssigns(module, cvId, x=0, y=0, lib='generic', cell='cds_thru', view='symbol', wireLength=0.5):
    height = getCellHeight(lib=lib, cell=cell, view=view)
    width = getCellWidth(lib=lib, cell=cell, view=view)

    x += (2*width + 2*wireLength)

    for assign in module.assigns:
        instId = cvId.createInst(lib, cell, view, None, x=x, y=y)
        if instId:
            lhs = assign.lhs
            rhs = ','.join(assign.rhs)
            instId.createTermWireStubsByTermName('src', lhs, wireLength)
            instId.createTermWireStubsByTermName('dst', rhs, wireLength)
            y -= 2 * height
        else:
            logger.error(f'Module {module.name} assign instance could not be created')


@lru_cache(maxsize=None)
def getCellWidth(lib='generic', cell='cds_thru', view='symbol'):
    cvId = itkdb.dbOpenCellViewByType(lib, cell, view)
    width = 0
    if cvId:
        width = cvId.userInstLayerBBox().width()
        cvId.close()
    return width


@lru_cache(maxsize=None)
def getCellHeight(lib='generic', cell='cds_thru', view='symbol'):
    cvId = itkdb.dbOpenCellViewByType(lib, cell, view)
    width = 0
    if cvId:
        width = cvId.userInstLayerBBox().height()
        cvId.close()
    return width


def getMaxHeightWidth(cvId, module, view):
    maxWidth = maxHeight = 0
    libDict = {}
    libSize = {}
    for cell in module.instanceCells:
        lib = cvId.findLibraryWithCell(cell)
        if lib and len(lib) == 1:
            lib = lib.pop()
            width = getCellWidth(lib=lib, cell=cell, view=view)
            height = getCellHeight(lib=lib, cell=cell, view=view)
            maxWidth = max(maxWidth, width)
            maxHeight = max(maxHeight, height)
            libDict[lib] = lib
            libSize[cell] = {
                'library': lib,
                'height': height,
                'width': width,
            }

    if maxWidth == 0 and maxHeight == 0:
        maxWidth, maxHeight = 20, 20
    return maxHeight, maxWidth, libDict


def instLibDict(cvId, module):
    libDict = {}
    for cell in module.instanceCells:
        lib = cvId.findLibraryWithCell(cell)
        if lib and len(lib) == 1:
            lib = lib.pop()
            libDict[cell] = lib
    return libDict


def getXYList(module, wireLength, x, y, undefined, view, libDict):
    instSet = module.instances

    xyList = {}
    definedSet = [inst for instName, inst in instSet.items() if inst.cell not in undefined]
    undefinedSet = [inst for instName, inst in instSet.items() if inst.cell in undefined]

    areaDict = defaultdict(list)
    for inst in definedSet:
        cell = inst.cell
        lib = libDict.get(cell, '')
        if lib:
            width = getCellWidth(lib, cell=cell, view=view)
            height = getCellHeight(lib, cell=cell, view=view)
            area = width * height
            areaDict[area] += [inst]
        else:
            logger.error(f'Library for {inst} not found')
            exit(1)

    for instKey in reversed(sorted(areaDict.keys())):
        instList = areaDict[instKey]
        for inst in instList:
            cell = getattr(inst, 'cell', '')
            lib = libDict.get(cell, '')
            if lib and cell:
                width = getCellWidth(lib, cell=cell, view=view)
                xyList[inst.name] = (x, y,)
                x += 2*width + 2 * wireLength
            else:
                logger.error(f'Library for {inst} not found')
                exit(1)

    xInital = x
    instCnt = len(undefinedSet)
    sqRootInstCnt = math.floor(math.sqrt(instCnt))
    maxHeight, maxWidth = 0,0
    for inst in undefinedSet:
        cell = inst.cell
        lib = libDict.get(cell, '')
        if lib:
            width = getCellWidth(lib, cell=cell, view=view)
            height = getCellHeight(lib, cell=cell, view=view)
            maxHeight = max(maxHeight, height)
            maxWidth = max(maxWidth, width)
        else:
            logger.error(f'Library for {inst} not found')
            exit(1)

    stepX = (maxWidth + (2 * wireLength)) * 1.5
    stepY = (maxHeight + (2 * wireLength)) * 1.5
    for cnt, inst in enumerate(undefinedSet):
        if cnt % sqRootInstCnt == 0 and cnt != 0:
            y -= stepY
            x = xInital
        xyList[inst.name] = (x, y,)
        x += stepX
    return xyList


def getNetName(module, instPort, ports, wires, length=4000):
    result = []
    for net in instPort.connection:
        found = ports.get(net, None)
        if not found:
            found = wires.get(net, net)
        result += [found]

    resultMsg = ','.join([str(i) for i in result])

    if len(resultMsg) > length:
        logger.warning(f'Module {module.name} port {instPort.name} net name is too long ({len(resultMsg):,} > {length}) \n{resultMsg}')

    return resultMsg


def getTermIdByName(cvId, name):
    termId = cvId.findTermByName(name)
    if termId:
        return termId
    for termId in cvId.terms():
        termName = termId.termName.split('<')[0]
        if termName == name:
            return termId
    return None


def checkForEmptyTerminals(instId):
    instTerms = instId.instTerms_V2()
    terms = instId.master.terms()
    if len(instTerms) != len(terms):
        termUsed = [instTerm.term.termName for instTerm in instId.instTerms()]
        termMaster = [term.termName for term in instId.master.terms()]
        x = 1

@timing
def buildInstances(module, cvId, undefined, x=0, y=0, wireLength=0.5, view='symbol'):

    x += 2*(wireLength * 2)
    if module.assigns:
        width = getCellWidth(lib='generic', cell='cds_thru', view=view)
        x += 2*(2*width + 2 * wireLength)

    # maxHeight, maxWidth, libDict = getMaxHeightWidth(cvId, module, view)

    # x += maxWidth
    libDict = instLibDict(cvId, module)
    xyList = getXYList(module, wireLength, x, y, undefined, view, libDict)

    wires = module.wires
    ports = module.ports
    for instName, inst in module.instances.items():
        lib = libDict.get(inst.cell, None)
        cell = inst.cell
        if lib:
            x, y = xyList[instName]
            instId = cvId.createInst(lib, cell, view, instName, x=x, y=y, cnt=1)
            if instId:
                master = instId.master
                for instPort in inst.portConnections:
                    portName = getTermIdByName(master, instPort.name)
                    net = getNetName(module, instPort, ports, wires)
                    if portName and net:
                        instTermId = instId.createTermWireStubsByTermName(portName, net, wireLength)
                        if not instTermId:
                            logger.error(f'Module {module.name} - Instance ({instName}) {lib} / {cell} / {view} port {instPort.name} not found')
                    else:
                        logger.error(f'Module {module.name} - Instance ({instName}) {lib} / {cell} / {view} port {instPort.name} not found')
                checkForEmptyTerminals(instId)
            else:
                logger.error(f'Module {module.name} - Instance ({instName}) {lib} / {cell} / {view} was not created')
        else:
            logger.error(f'Module {module.name} - Can not find library for instance {instName} ({cell})')


def deleteCell(lib, cell, view):
    timer = startTimer()
    result = Cadence.deleteCellView(lib, cell, view)
    msg = "Success" if result else "Failure"
    writeTimerMsg(f'{msg} - Deleting Cell {lib} / {cell} / {view} took', timer)
    if not result:
        exit(1)


def isPwr(term):
    result = [sig.sigType == 'supply' for sig in term.net.signals()]
    return any(result)


def isGnd(term):
    result = [sig.sigType == 'ground' for sig in term.net.signals()]
    return any(result)


tsg = '''
defcell("{{name}}"
   {% if show["ip"]  %} input( {{ports["ip"]}} ) {% endif %}
   {% if show["op"] %} output( {{ports["op"]}} ) {% endif %}
   {% if show["io"] %} io( {{ports["io"]}} ) {% endif %}
    defsymbol(
        pinLocSpec(
           {% if show["left"] %} leftPins( {{ports["left"]}} ) {% endif %}
           {% if show["right"] %} rightPins( {{ports["right"]}} ) {% endif %}
           {% if show["top"] %} topPins( {{ports["top"]}} ) {% endif %}
           {% if show["bottom"] %} bottomPins( {{ports["bottom"]}} ) {% endif %}
        )
        symbolLabels(
            defLabel(
                name("{pinName}")
                location("0:1.15*stubLength")
                labelType(normalLabel)
                orientation(R270)
                justification(centerRight)
                layer(pin)
                purpose(label)
                fontHeight(0.062500)
                fontStyle(stick)
                isOverbar(nil)
                apply(bottom)
            )
            defLabel(
                name("{pinName}")
                location("0:-1.15*stubLength")
                labelType(normalLabel)
                orientation(R270)
                justification(centerLeft)
                layer(pin)
                purpose(label)
                fontHeight(0.062500)
                fontStyle(stick)
                isOverbar(nil)
                apply(top)
            )
            defLabel(
                name("{pinName}")
                location("-1.15*stubLength:0")
                labelType(normalLabel)
                orientation(R0)
                justification(centerRight)
                layer(pin)
                purpose(label)
                fontHeight(0.062500)
                fontStyle(stick)
                isOverbar(nil)
                apply(right)
            )
            defLabel(
                name("{pinName}")
                location("1.15*stubLength:0")
                labelType(normalLabel)
                orientation(R0)
                justification(centerLeft)
                layer(pin)
                purpose(label)
                fontHeight(0.062500)
                fontStyle(stick)
                isOverbar(nil)
                apply(left)
            )
            defLabel(
                name("{netExpression}")
                location("0.15*stubLength+0.02:0.035")
                labelType(ILLabel)
                orientation(R0)
                justification(lowerLeft)
                layer(pin)
                purpose(annotate)
                fontHeight(0.04375)
                fontStyle(stick)
                isOverbar(nil)
                apply(left)
            )
            defLabel(
                name("{netExpression}")
                location("-0.1*stubLength-0.01:0.035")
                labelType(ILLabel)
                orientation(R0)
                justification(lowerRight)
                layer(pin)
                purpose(annotate)
                fontHeight(0.04375)
                fontStyle(stick)
                isOverbar(nil)
                apply(right)
            )
            defLabel(
                name("{netExpression}")
                location("-0.035:-0.1*stubLength-0.01")
                labelType(ILLabel)
                orientation(R90)
                justification(lowerRight)
                layer(pin)
                purpose(annotate)
                fontHeight(0.04375)
                fontStyle(stick)
                isOverbar(nil)
                apply(top)
            )
            defLabel(
                name("{netExpression}")
                location("-0.035:0.15*stubLength+0.02")
                labelType(ILLabel)
                orientation(R90)
                justification(lowerLeft)
                layer(pin)
                purpose(annotate)
                fontHeight(0.04375)
                fontStyle(stick)
                isOverbar(nil)
                apply(bottom)
            )
            defLabel(
                name("[@instanceName]")
                ;location("xright:ytop")
                location("(xleft + xright)/2:(ytop + ybottom)/4")
                labelType(NLPLabel)
                orientation(R0)
                justification(centerCenter)
                layer(instance)
                purpose(label)
                fontHeight(0.3)
                fontStyle(stick)
                apply(cellview)
            )
            defLabel(
                name("[@partName]")
                location("(xleft + xright)/2:3*(ytop + ybottom)/4")
                labelType(NLPLabel)
                orientation(R0)
                justification(centerCenter)
                layer(device)
                purpose(label)
                fontHeight(0.3)
                fontStyle(stick)
                apply(cellview)
            )
        )
        symbolParam(
            origin = topLeftPin
            wireSpacing = 0.125000
            wireLength = 0.250000
            labelHeight = 0.062500
            vSideLength = 0.000000
            hSideLength = 0.000000
        )
    )
)


'''

@timing
def buildSymbol(module, cvId, symbolView='symbol', sortSymbolPinsBySide=False,
                topPortList=None, bottomPortList=None, rightPortList=None, leftPortList=None,
                cnt=0):
    if cnt > 1:
        logger.error(f'Can not create symbol view for module {module.name}')
        exit(1)

    justName = lambda x: f'"{x.termName}"'
    isInput = lambda x: x.direction == 'input'
    isOutput = lambda x: x.direction == 'output'
    isInputOutput = lambda x: x.direction == 'inputOutput'
    isSupply = lambda x: isPwr(x)
    isGround = lambda x: isGnd(x)
    isSupplyOrGnd = lambda x: isSupply(x) or isGround(x)
    notSupplyOrGnd = lambda x: not isSupplyOrGnd(x)
    isInputOrInOutAndNotPwrGnd = lambda x: (isInput(x) or isInputOutput(x)) and notSupplyOrGnd(x)
    # isSupplyOrnotSupplyOrGnd = lambda x : isPwr(x) or notSupplyOrGnd(x)

    inputList = sorted([justName(term) for term in cvId.terms() if isInput(term)])
    outputList = sorted([justName(term) for term in cvId.terms() if isOutput(term)])
    inOutList = sorted([justName(term) for term in cvId.terms() if isInputOutput(term)])

    leftListFound = sorted([justName(term) for term in cvId.terms() if isInputOrInOutAndNotPwrGnd(term)])
    rightListFound = sorted([justName(term) for term in cvId.terms() if isOutput(term) and notSupplyOrGnd(term)])
    topListFound = sorted([justName(term) for term in cvId.terms() if isSupply(term)])
    bottomListFound = sorted([justName(term) for term in cvId.terms() if isGnd(term)])
    # topListFound = []
    # bottomListFound = []

    if sortSymbolPinsBySide:
        leftListFound = sorted(leftListFound)
        rightListFound = sorted(rightListFound)
        topListFound = sorted(topListFound)
        bottomListFound = sorted(bottomListFound)

    topList = topPortList or topListFound
    bottomList = bottomPortList or bottomListFound
    rightList = rightPortList or rightListFound
    leftList = leftPortList or leftListFound

    topList = list(reversed(topList))
    bottomList = list(reversed(bottomList))
    rightList = list(reversed(rightList))
    leftList = list(reversed(leftList))

    ports = {}
    show = {}
    ports["ip"] = ','.join(inputList)
    ports["op"] = ','.join(outputList)
    ports["io"] = ','.join(inOutList)
    ports["left"] = ','.join(leftList)
    ports["right"] = ','.join(rightList)
    ports["top"] = ','.join(topList)
    ports["bottom"] = ','.join(bottomList)
    show["ip"] = len(ports["ip"])
    show["op"] = len(ports["op"])
    show["io"] = len(ports["io"])
    show["left"] = len(leftList)
    show["right"] = len(rightList)
    show["top"] = len(topList)
    show["bottom"] = len(bottomList)

    current_time = time.ctime()[4:]

    environment = jinja2.Environment()
    template = environment.from_string(tsg)
    tsgFile = template.render(name=module.name, show=show, ports=ports, asctime=current_time)

    with tempfile.NamedTemporaryFile(mode='w') as fp:
        fp.write(tsgFile)
        fp.flush()
        fp.seek(0)

        cmd = f'tsg( "{cvId.lib}" "{fp.name}" )'
        skill = skillCmd(cmd)

        if skill == 'ERROR' or skill == [None]:
            # logger.info(f'Module {module.name} - Calling Create Symbol again due to skill {skill}')
            buildSymbol(module, cvId, topPortList=topPortList, bottomPortList=bottomPortList,
                              rightPortList=rightPortList, leftPortList=leftPortList, symbolView=symbolView,
                              sortSymbolPinsBySide=sortSymbolPinsBySide, cnt=cnt + 1)


def checkPorts(module, cvId):
    termList = [term.termName for term in cvId.terms()]
    termsNotFound = [port for port in module.ports.keys() if port not in termList]
    if termsNotFound:
        msgStr = f'The Following Terminals were not found in the {module.name} {cvId.cellViewType}'
        msg = ['']
        msg += [msgStr]
        msg += ['-' * len(msgStr)]
        msg += [f'{cnt:3d}. {term}' for cnt, term in enumerate(sorted(termsNotFound), 1)]
        logger.error('\n'.join(msg) + '\n')

    return termsNotFound


def checkInstances(module, cvId):
    instList = [inst.instName.split('<')[0] for inst in cvId.instances()]
    instNotFound = [svInst.name for svInst in module.instances.key() if not any([inst == svInst.name for inst in instList])]

    if instNotFound:
        msgStr = f'The Following Instances were not found in the {module.name} {cvId.cvId.cellViewType}'
        msg = ['']
        msg += [msgStr]
        msg += ['-'*len(msgStr)]
        # for cnt, inst in enumerate(instNotFound):
        msg += [f'{cnt:3d}. {inst}' for cnt, inst in enumerate(sorted(instNotFound), 1)]
        logger.error('\n'.join(msg) + '\n')

    return instNotFound


def checkSchInstancePortsAreConnectioned(cvId):
    diffResult = []
    for inst in cvId.instances():
        if inst.libName == 'basic':
            continue

        instTermNames = {instTerm.instTermName for instTerm in inst.instTerms_V2()}
        termNames = {term.termName for term in inst.master.terms()}

        diff = termNames.symmetric_difference(instTermNames)

        if diff:
            msg = (f'In {cvId.libName} / {cvId.cellName} / {cvId.viewName} Inst ({inst.instName}) '
                   f'has port(s) unconnected:\n')
            underline = '-'*(len(msg)+10) + '\n'
            msg2 = [f'{cnt:3d}. {i}\n' for cnt, i in enumerate(sorted(diff), 1)]
            logger.error('\n' + msg + underline + '\n'.join(msg2) + '\n')

        diffResult += [bool(diff)]
    return any(diffResult)

@timing
def checkSchematic(module, cvId, args):
    if args.disableSchematicCheck:
        return

    termsNotFound = checkPorts(module, cvId)
    instNotFounds = checkInstances(module, cvId)
    diffResults = checkSchInstancePortsAreConnectioned(cvId)

    if (termsNotFound or instNotFounds or diffResults) and args.checkSchematic:
        exit(1)


def buildSchematic(module, args):
    start = startTimer()

    wireLength = args.wireLength
    library = args.library
    view = args.schView
    libraryList = args.libraryList + [library]
    undefined = getattr(args, 'undefined', set())

    # deleteCell(library, module, view)
    with Cadence(library, module.name, view, mode='wc', libraryList=libraryList) as cvId:
        
        _, portMsg = buildPorts(module, cvId, wireLength=wireLength)
            
        _, assignMsg = buildAssigns(module, cvId, wireLength=wireLength)
        
        _, instMsg = buildInstances(module, cvId, undefined, wireLength=wireLength)
        
        _, checkMsg = checkSchematic(module, cvId, args)
                
        _, symbolMsg = buildSymbol(module, cvId, symbolView=args.symbolView)

    totalMsg = getTimeDelta(start)

    logger.info(f'Building Schematic {module.name} '
                f'port {timerPercentage(portMsg, totalMsg)} '
                f'assign {timerPercentage(assignMsg, totalMsg)} '
                f'instances {timerPercentage(instMsg, totalMsg)} '
                f'Check Sch {timerPercentage(checkMsg, totalMsg)} '
                f'symbol {timerPercentage(symbolMsg, totalMsg)} '
                f'-> total {str(totalMsg)}')


def buildSchematicsByLevel(args, executor, level, moduleList):
        start = startTimer()

        # Submit tasks to the executor for building schematics
        futures = [executor.submit(buildSchematic, module, args) for module in moduleList]
        wait(futures)  # Wait for all tasks to complete
        checkForFutureError(futures)  # Check for any errors in the completed tasks

        # Log the time taken for building schematics at the current level
        writeTimerMsg(f'Building Level {level} (cell count: {len(moduleList)}) took', start)


@timing
def buildSchematicsInOrder(args, build_order):
    loadAllCxt()
    with ProcessPoolExecutor(max_workers=args.multicore) as executor:
        [buildSchematicsByLevel(args, executor, level, build_order[level]) for level in sorted(build_order.keys(), reverse=True)]


def loadPickle():
    with open("data.pkl", "rb") as f:
        start = startTimer()
        results = pickle.load(f)
        writeTimerMsg(f'Loading pickle data took', start)
        return results


def writePickle(results):
    with open("data.pkl", "wb") as f:
        start = startTimer()
        pickle.dump(results, f, protocol=pickle.HIGHEST_PROTOCOL)
        writeTimerMsg(f'Writing pickle data took', start)


def printLogInfo(argv, args, width=25):
    title()

    logger.info(f'Command Line:\n{sys.argv[0]} {" ".join(argv)}\n')

    logger.warning('Some information will only be printed to the screen and not to the log file.')

    widthMax = max([len(i) + 1 for i in vars(args).keys()] + [width])

    logger.info('-'*widthMax)
    logger.info(f'-- {"User":{widthMax}} : {os.getenv("USER")}')
    logger.info(f'-- {"Computer":{widthMax}} : {os.getenv("HOSTNAME")}')
    logger.info(f'-- {"Date":{widthMax}} : {datetime.now().strftime("%H:%M:%S %B %d %Y")}')
    logger.info(f'-- {"Script Run Directory":{widthMax}} : {os.getcwd()}')

    # spacer = ',\n' + ' ' * 7 + '-- ' + ' '*widthMax + ' : '
    spacer = ',\n' + ' ' * 10 + ' '*widthMax + ' : '
    for k, v in sorted(vars(args).items()):
        msg = f'-- {k:{widthMax}} : {spacer.join([i for i in v] if v else [])}' if k in ['sv_files', 'svConfig'] else \
              f'-- {k:{widthMax}} : {v.name if v else "Not Used"}' if k == 'config' else \
              f'-- {k:{widthMax}} : {spacer.join(v) if v else []}' if k == 'libraryList' else \
              f'-- {k:{widthMax}} : {str(v)}'
        logger.info(msg)
    logger.info('-'*widthMax + '\n')


def checkThatLibraryExists(args):
    ddId = itkdb.ddGetObj(args.library)
    if not ddId:
        logger.error(f'Library {args.library} not found')
        exit(1)


def multicore(args):
    if not args.multicore:
        args.multicore = os.cpu_count()

    elif int(args.multicore) > os.cpu_count():
        logger.info(f'Number of CPUs requested {args.multicore} is larger then number of CPUs available\n'
                    f'Setting CPU cores to {os.cpu_count()}')
        args.multicore = os.cpu_count()

    elif int(args.multicore) < 0:
        args.multicore = 1


def parseArgs(argv):
    parser = ArgumentParser(
        prog='svImport.py',
        description='Import System Verilog files into Cadence Schematic View',
    )

    # verible = '/tools/site/verible_github_precompile/0.0-3933/bin/verible-verilog-syntax'

    # parser.add_argument('--loadResults', required=False, action='store_true',
    #                     help='Use Pickled Data for debug')

    parser.add_argument('--library', required=True, type=str, default='',
                        help='Library in which to write cells to')

    parser.add_argument('--top_level_module', required=False, type=str, default='',
                        help='Name of the top level module')

    # parser.add_argument('--sv_parser', required=False, type=str, default=verible,
    #                     help='verible-verilog-syntax executable location')

    parser.add_argument('--runDir', required=False, type=str, default='.',
                        help='Directory where tool is run from')

    parser.add_argument("--sv_files", required=True, type=str, nargs='+',
                        help='System Verilog Files')

    parser.add_argument('--wireLength', required=False, type=float, default=0.5,
                        help='Length of wire stub in schematic')

    parser.add_argument('--libraryList', required=False, nargs='+',
                        help='List of Libraries to search for cells. If not specified, all libraries will be searched.')

    parser.add_argument('--schView', required=False, type=str, default='schematic',
                        help='Schematic view name')

    parser.add_argument('--symbolView', required=False, type=str, default='symbol',
                        help='Symbol view name')

    parser.add_argument('--multicore', required=False, type=int, default=None,
                        help='number of cores to use')

    parser.add_argument('--disableSchematicCheck', required=False, action='store_true',
                        help='Disable Checks of the Cells')

    args = parser.parse_args(argv)

    multicore(args)

    printLogInfo(argv, args)

    return args


def setupRun(runDir, skillPath=''):
    orig_pwd = os.getcwd()
    os.chdir(runDir)
    orig_skill = os.getenv('SKILL_PATH', 'NotFOUND')
    os.environ['SKILL_PATH'] = skillPath
    return orig_pwd, orig_skill


def skillCmd(cmd):
    logger.debug(f'Skill cmd: {cmd}')
    skill = itkdb.ilTopLevelCmd(cmd)
    logger.debug(f'Skill cmd Result: {skill}')
    return skill


def loadAllCxt():
    cdsHome = os.getenv('CDS_HOME')
    if cdsHome:
        logger.info('Loading CXT files into Skill Interp, Errors shown here are ok.')
        # cxtFiles = pathlib.Path(cdsHome).glob('**/*.cxt')
        cxtFiles = [
            pathlib.Path(f'{cdsHome}/tools/dfII/etc/context/64bit/schematic.cxt'),
            pathlib.Path(f'{cdsHome}/tools/dfII/etc/context/64bit/schView.cxt'),
        ]
        for cxtFile in cxtFiles:
            cmd = f'isContextLoaded("{cxtFile.stem}")'
            result = skillCmd(cmd)
            if result != ['t']:                
                cmd = f'loadContext("{cxtFile}")'
                skillCmd(cmd)
                
                cmd = f'callInitProc({cxtFile.stem})'
                skillCmd(cmd)
            else:
                logger.debug(f'Skipping loading {cxtFile} - Already Loaded')

        # Dummy missing commands to get TSG to run
        # cmd = lambda x: skillCmd(f'procedure({x}(@rest args) printf("{x}%A\\n" args) )')
        quiet = lambda x: skillCmd(f'procedure({x}(@rest args) t )')
        quiet('hiGetAttention')
        quiet('schIsAllDigits')
        quiet('schiGlueLabel')
        skillCmd('tsgPinGraphicMasters=list()')
        # cmd('schGetEnv')
        skillCmd(f'procedure(schGetEnv(@rest args) 0.0625 )')

        logger.info('Done Loading CXT files - Errors are NOT ok again')

@timing
def parseVerible(args):
    try:
        modules = project_verilog_parser(args.sv_files)
    except Exception as e:
        logger.error(f'Parser Error {e}')
        exit(1)

    return modules

@timing
def parseSVFiles(args):
    if args.loadResults:
        modules = loadPickle()
    else:
        modules = parseVerible(args)
        # writePickle(modules)

    return modules


def timerPercentage(toolMsg, totalMsg, tab=False):
    percent = toolMsg / totalMsg * 100
    char = '\t' if tab else ' '
    return f'{str(toolMsg)}{char}({percent:.1f}%)'



def importSVFiles(args):
    checkThatLibraryExists(args)

    start = startTimer()

    svParsed, parseMsg = parseVerible(args)        

    module_build_order, build_msg = buildOrder(args, svParsed)
    
    _, schematicMsg =  buildSchematicsInOrder(args, module_build_order)    

    totalMsg = getTimeDelta(start)

    logger.info(f'System Verilog Import Summary\n'                
                f'Parse Verilog  \t{timerPercentage(parseMsg, totalMsg, True)}\n'
                f'Build Order    \t{timerPercentage(build_msg, totalMsg, True)}\n'
                f'schematic Build\t{timerPercentage(schematicMsg, totalMsg, True)}\n'
                '----------------------------------\n'
                f'Total Time {str(totalMsg)}\n')


def main(argv):
    args = parseArgs(argv)
    shutDown = setupRun(args.runDir)

    importSVFiles(args)

    setupRun(*shutDown)
    done()


if '__main__' == __name__:

    dirName = "/group/cad/gmichael/pdp/pdp/pdp/utils/svImport/sv/VanHalen/modules"
    filePaths = getSVFiles(dirName)
    # filePaths = [f'{dirName}/digtop.v']

    # filePaths = [os.path.join(dirName, 'SNPS_CLOCK_GATE_HIGH_WARP_GFIFO_MEMORY__37__2__1__3__1__0_0_1.v')]
    # filePaths = [os.path.join(dirName, 'src_magcomp_clip__1__28_1.v')]
    # filePaths = [os.path.join(dirName, 'WARP_GFIFO_MEMORY__37__2__1__3__1__0_0.v')]

    # adc_dec_allrates_alu__27__26_1 - SVS Failure
    # adc_dec_allrates_adder__27_1 instance intadd_283_U2/CO port is not connected to intadd_283_n24 net in testGFM library
    # Could be difference between SV files that were import for vanhalen_chip_routed and what I imported
    # filePaths = [os.path.join(dirName, 'adc_dec_allrates_alu__27__26_1.v')]

    # filePaths = [os.path.join(dirName, 'WARP_MAC__28__3__25__26__3__23__20__4__16__3__3__2__4__0__1__1__1_0_DW01_add_J25_2_1.v')]
    # filePaths = [os.path.join(dirName, 'adc_dec_allrates_iir_decby2_22_0_16_1_2_2_6_0.v')]
    # filePaths = [os.path.join(dirName, 'WARP_MAC__28__3__25__26__3__23__20__4__16__3__3__2__4__0__1__1__1_0.v')]
    # filePaths = [os.path.join(dirName, 'ippl_attn_calc__20__28__10__11__10__9__4_0_DW01_sub_J22_5_1.v')]

    # filePaths = [os.path.join(dirName,  'msm_wake_fsm_0.v')]
    filePaths = [os.path.join(dirName, 'r8051xc2_0.v')]

    # dac_subsys_0 & mlc_hybrid_loop_0 aren't not LVS clean.
    # The net names are too long for virtuoso.
    #filePaths = [os.path.join(dirName, 'dac_subsys_0.v')]

    # Turn match ports by name off so schematics will match.
    # Port names have changed due to net name length.
    # filePaths = [os.path.join(dirName, 'mlc_hybrid_loop_0.v')]


    topName = 'digtop'

    # filePaths = [f'{dirName}/testCase.v']
    # topName = 'fakeDigTop'

    runDir = '/proj/vanhalen/workareas/gmichael/trunk/cadence'

    libListStr = ('basic alromg55lpxa512x32m8_r1p0 al1prfg55lpxa1024x32m4_bawtwm_r1p0 al1prfg55lpxa128x26m2_bawt_r1p0 '
                  'al1prfg55lpxa256x8m4_bawt_r1p0 al1prfg55lpxa256x32m4_bawtwm_r1p0 crus55lpx_digital '
                  'crus55lpx_fillers tiecells al1prfg55lpxa128x28m2_bawt_r1p0 al1prfg55lpxa64x32m2_bawt_r1p0 '
                  'sc9_55lpx_pmk_hvt_w3 sc9_55lpx_base_hvt_w3_80n sc9_55lpx_base_rvt_w3 sc9_55lpx_base_hvt_w3')
    libList = libListStr.split()

    argVar = [
        '--top_level_module',   topName,
        '--library',            'testGFM_v3',
        '--runDir',             runDir,
        # '--loadResults',
        '--sv_files',           *filePaths,
        '--libraryList',        *libList,
        '--multicore', '8',
        '--disableSchematicCheck',
    ]

    if len(sys.argv[1:]) != 0:
        argVar = None

    main(argv=argVar)
