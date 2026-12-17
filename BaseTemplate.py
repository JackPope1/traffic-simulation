#reading from sprite sheets, moveable camera, change spawn rate based of how many start nodes, make rror box pop up instead of print statements
#toolbar sliders, removing edges
import pygame
from pygame.locals import *
import tkinter as tk
from tkinter import *
import os
import math
import networkx as nx
import random
import threading
import json
import sqlite3
import sys
import heapq
pygame.init()
# Check if userID and simulationID arguments are provided
#if len(sys.argv) >= 2:  # Check for userID and simulationID
    #try:
        #Parse and strip whitespace from userID and simulationID
        #userID = sys.argv[1].strip()
        #userID = int(userID) if userID.isdigit() else None  # Ensure userID is a valid integer

        #if len(sys.argv) >= 3: #simulation may not have an ID
            #simulationID = sys.argv[2].strip()
            #simulationID = int(simulationID) if simulationID.isdigit() else None  # Ensure simulationID is a valid integer
        #else:
            #simulationID = None  # SimulationID is not provided
        #print("UserID ", userID)
        #print("SimulationID ", simulationID)
        #if userID is not None and simulationID is not None:
            # Construct the filename based on userID and simulationID
            #saveDir = 'simulations'
            #filename = f"{userID}_{simulationID}.json"
            #loadPath = os.path.join(saveDir, filename)

            # Check if the file exists
            #if not os.path.isfile(loadPath):
                #if there's no file then initialise empty variables
                #print("new simulation")
                #GadjacencyList = {}
                #GroadCells = {}
                #GlockedCells = []
                #GlAdjacencyList = {}
                #Glanes = {}
            #else:
                # Load simulation data from the JSON file
                #with open(loadPath, 'r') as f:
                    #simData = json.load(f)

                # Parse and process data as needed
                #GadjacencyList = {key: value for key, value in simData.get("adjacencyList", {}).items()}
                #GroadCells = {key: value for key, value in simData.get("roadCells", {}).items()}
                #GroadCells = {tuple(map(int, key.strip("()").split(", "))): value for key, value in GroadCells.items()}
                #GlockedCells = [list(map(int, cell)) for cell in simData.get("lockedCells", [])]
                #GlAdjacencyList = {key: value for key, value in simData.get("lAdjacencyList", {}).items()}
                #GlAdjacencyList = {tuple(map(int, key.strip("()").split(", "))): value for key, value in GlAdjacencyList.items()}

                # Ensure all values in lAdjacencyList are lists of tuples
                #GlAdjacencyList = {
                    #key: [tuple(neighbor) for neighbor in value]  # Convert each list in the value list to a tuple
                    #for key, value in GlAdjacencyList.items()
                #}
                #Glanes = {key: value for key, value in simData.get("lanes", {}).items()}
            # More processing code can be added here if needed
        #else:
            #print("Error: Invalid or missing UserID and/or SimulationID.")
    #except ValueError:
        #print("Error: Invalid format for UserID or SimulationID. Ensure they are integers.")
#else:
    #print("Error: Insufficient arguments provided. Expected userID and simulationID.")

os.chdir(os.path.dirname(os.path.abspath(__file__)))  # Set working directory to script location

class SimulationEditor:
    def __init__(self):
        self.root = tk.Tk() #create the main tkinter window
        self.root.state("zoomed") #Maximise the window
        self.root.resizable(False, False) # make it so the window is non-resizable
        self.frameWidth = 1000
        self.frameHeight = 800
        self.Frame = tk.Frame(self.root, width=self.frameWidth, height=self.frameHeight) #create a frame for embedding pygame
        self.Frame.place(x=0, y=0)
        os.environ["SDL_WINDOWID"] = str(self.Frame.winfo_id()) # set the window ID for embedding pygame
        os.environ["SDL_VIDEODRIVER"] = 'windib'
        pygame.display.init() # initialise the pygame display
        self.window = pygame.display.set_mode((self.Frame.winfo_width(), self.Frame.winfo_height()), DOUBLEBUF) # creates a pygame window in the tkinter frame
        self.clock = pygame.time.Clock() # create clock object to manage frame rate
        self.cellSize = 9 #defines the cell size
        self.roadSize = 18
        self.gridSize = 80 #defines the grid size
        self.simulationActive = False #Flag to control the state of the simulation
        self.placeRoadMode = False #Flag to control the road placement mode
        self.deleteRoadMode = False #Flag to control the road deletion mode
        self.juncMode = False
        self.isJunction = None
        self.graph = Graph() #create an instance of the graph class to manage the network
        self.lastCell = None #used to track the last cell that has been interacted with
        self.buttonImage = self.loadImage("Assets/buttonImage.jpg", (120,36)) #loads the button image
        self.buttons = [ #creates the buttons for the user interface
                Button(self, self.graph, self.buttonImage,(120,36),(800,20),"Run"),
                Button(self, self.graph, self.buttonImage, (120,36), (800,65), "Place Road"),
                Button(self, self.graph, self.buttonImage, (120,36), (800,110), "Delete Road"),
                Button(self, self.graph, self.buttonImage, (120,30), (800, 155), "Junc"),
                Button(self, self.graph, self.buttonImage, (120,36), (675, 2), "Save"),
                Button(self, self.graph, self.buttonImage, (120,36), (535, 2), "Exit")
                
            ]
        self.roadImages = { #loads road images
            "straight" : self.loadImage("Assets/roadSectionStraight.jpg", (36, 36)),
            "turn" : self.loadImage("Assets/roadSectionTurn.png", (36,36)),
            "junc" : self.loadImage("Assets/juncImage.jpg", (36, 36))
        }
        
        self.carSize = (17, 8)  #defines the size of the car    
        self.carPath = [] #defines the path the car will travel
        self.carIndex = 0 #tracks car's position of the car along the path
        self.carSpeed = 60 #defines the speed of the car
        self.cars = [] #list to store the instances of cars
        self.InflowRate = 0.5
        self.timer = None
        self.lights = []
        self.toolbar = Toolbar(self, self.root, self.root.winfo_screenwidth() - self.frameWidth, self.root.winfo_screenheight(), "white") #create an instance of the graph class to allow for additional controls
        self.toolbar.place(x=self.frameWidth, y=0) #place the tool bar on the right side of the window in the remaining space
        self.generateButtons() #create the buttons for the user interface
        self.createLGrid() #creates the grid for the simulation
        self.createVGrid()
        self.simulationLoop() #starts the simulation loop
    
    def updateValue(self, type, val):
        if type == "SpeedLimit":
            for car in self.cars:
                car.maxSpeed = val

    def alterInflow(self, val):
        self.InflowRate = val        
            
    def addCar(self, path, speed): #adds a car to the simulation by creating an instance of the class
        car = Car(path, speed, self.LgridCoords, self.carSize, self, self.graph) #create a car instane
        self.cars.append(car) #add the car to the list of cars

    def moveCars(self, deltaTime): #calls the move function for every car in the simulation
        for car in self.cars:
            car.move(deltaTime) #moves each car
    
    def drawCars(self):
        for car in self.cars:
            car.draw(self.window) #draws each car
    
    def setCarPath(self, path): #set the path for the car
        self.carPath = path 
    
    def dijkstraShortestPath(self, graph, startNode, endNode): #find the shortest path between the 2 nodes the car will travel to and from
        # Dictionary to store the shortest known distances to each node
        distances = {node: float("inf") for node in graph.nodes}
        distances[startNode] = 0
        # Dictionary to store the previous node in the optimal path
        previousNodes = {node: None for node in graph.nodes}
        # Priority queue to keep track of nodes to explore (distance, node)
        priorityQueue = [(0, startNode)]
        while priorityQueue:
            # Get the node with the smallest distance
            currentDistance, currentNode = heapq.heappop(priorityQueue)
            # Skip if the current node has already been visited or if the distance is not optimal
            if currentDistance > distances[currentNode]:
                continue
            # Early exit if we reach the target node
            if currentNode == endNode:
                break
            # Explore neighbors
            for neighbor in graph.neighbors(currentNode):
                weight = graph[currentNode][neighbor].get("weight", 1)  # Use 1 as default weight if not specified
                # Calculate the distance to the neighboring node
                newDistance = currentDistance + weight
                # Update distances if a shorter path is found
                if newDistance < distances[neighbor]:
                    distances[neighbor] = newDistance
                    previousNodes[neighbor] = currentNode
                    heapq.heappush(priorityQueue, (newDistance, neighbor))
        # Reconstruct the path
        path = []
        currentNode = endNode
        while currentNode is not None:
            path.append(currentNode)
            currentNode = previousNodes.get(currentNode)

        # Return the path in the correct order or an empty path if not reachable
        return path[::-1] if path and path[-1] == startNode else []
   
    def startCarMovement(self): #initiates car movement by finding a valid path then spawning a car
        inSpawn = False
        connectedEndNodePairs = self.graph.findRoadEnds()  # Find pairs of connected end nodes
        if connectedEndNodePairs:
            startNode, endNode = random.choice(connectedEndNodePairs)  # Choose a random pair of connected end nodes
            if startNode is not None and endNode is not None:
                nxGraph = self.graph.createGraphFromEdges()  # Create a graph from the adjacency list for pathfinding
                try:
                    self.carPath = self.dijkstraShortestPath(nxGraph, startNode, endNode)  # Find the shortest path between the selected nodes
                    #Find the position of the start node in the car path
                    position = None
                    for i in range(len(self.carPath)):
                        if startNode == self.carPath[i]:
                            position = i
                            break
                    if position is not None: #check the spawn area for any existing cars
                        for i in range(2,-1,-1): #look up to 3 positions ahead from starting point
                            temp = self.LgridCoords[self.carPath[position+i][0]][self.carPath[position+i][1]] #finds the coordinates of the start point

                            if self.cars: #checks if there are any cars in the simulation
                                for car in self.cars:
                                    if car.rect.collidepoint(temp) == True: #check if any car is occupying the spawn point
                                        inSpawn = True 
                                        break
                                if inSpawn == True:  #if a car is in the spawnpoint do not spawn
                                    break
                        if inSpawn == False:
                            self.addCar(self.carPath, self.carSpeed)  # Add a car to the simulation
                    
                except nx.NetworkXNoPath: #Handles when no path exists between the nodes
                    print(f"No path between {startNode} and {endNode}.")
            else:
                print("Failed to find end nodes.")
        else:
            print("No connected end nodes to start car movement.")
        
        if self.simulationActive:
            self.scheduleTimer()

    def updateGameScreen(self): #updates the display
        pygame.display.flip() 
        pygame.display.update()

    def rotateImage(self, image, size, angle): #rotates and scales the image
        return pygame.transform.rotate(pygame.transform.scale(image, size), angle) 

    def generateButtons(self): #generates the buttons for the display
        font = pygame.font.Font(None, 20) #create a font object
        rect = pygame.draw.rect(self.window, (255, 255, 255), (792, 4, 72, 36)) #draw a rectangle for the button
        text = "Place Road"
        textSurface = font.render(text, True, (0, 0, 0)) #render the button text
        textRect = textSurface.get_rect(center=rect.center) #get the text rectangle
        self.window.blit(textSurface, textRect) #draw the text on the button
        rect2 = pygame.draw.rect(self.window, (255, 255, 255), (896, 4, 72, 36)) #draw a second rectangle for the seccond button
        text2 = "Delete Road"
        textSurface2 = font.render(text2, True, (0, 0, 0)) #render the button text
        textRect2 = textSurface2.get_rect(center=rect2.center) #get the text rectangle
        self.window.blit(textSurface2, textRect2) #draw the text on button
        
    def getCell(self): #gets the cell the mouse is hovering over
        row = (self.mouseY - 40) // (self.roadSize) #calculate the row based on the mouses Y coordinate
        col = (self.mouseX - 40) // (self.roadSize) #calculate the column based on the mouses X coordinate
        self.cell = self.VgridCoords[row][col] #get the cell position
        return self.cell #return the cell position
    
    def calcTurningAngle(self, cellID, neighbours): #calculates the angle to turn the road sections
        row, col = cellID #extract the row and column of the cell
        neighbour1, neighbour2 = neighbours #extract the neighbouring cells
        #return a certain angle based on the positioning of the neighbouring cells
        if neighbour1[0] < row and neighbour2[1] < col:
            return 270
        elif neighbour1[0] < row and neighbour2[1] > col:
            return 180
        elif neighbour1[0] > row and neighbour2[1] < col:
            return 0
        elif neighbour1[0] > row and neighbour2[1] > col:
            return 90
        return 0

    def roadOrientation(self, adjacencyList, currentCell, currentAngle, update):
        #Initialize the variable to hold the neighbour
        neighbourToCCell = None
        neighbour = self.lastCell

        # Find the neighbour node for the given roadID
        for node, neighbors in adjacencyList.items():
            if currentCell in neighbors:
                neighbourToCCell = node #set the connected neighbour
                break
                # Exit the loop once the neighbour is found
        
        #If no neighbour can be found, take attempt to take the neighbour directly from the list
        if neighbourToCCell == None:
            if currentCell in adjacencyList and len(adjacencyList) >=2:
                neighbourToCCell = adjacencyList[currentCell]
        #if still no neighbour is found, assume its a straight road and return default orientation
        if neighbourToCCell == None:
            return "straight", 0
        #check if the current cell forms a turning piece with its neighbours
        result, cells = self.checkTurningPiece(currentCell)
        if result == True: #if a turning piece is detected
            row, col = currentCell
            connections = []
            # Check connections in all directions
            if (cells[0] == (row + self.adjacentPositions[0][0], col + self.adjacentPositions[0][1]) or cells[1] == (row + self.adjacentPositions[0][0], col + self.adjacentPositions[0][1])) and update == "updating":
                connections.append("up")
            if (cells[0] == (row + self.adjacentPositions[1][0], col + self.adjacentPositions[1][1]) or cells[1] == (row + self.adjacentPositions[1][0], col + self.adjacentPositions[1][1])) and update == "updating":
                connections.append("down")
            if (cells[0] == (row + self.adjacentPositions[2][0], col + self.adjacentPositions[2][1]) or cells[1] == (row + self.adjacentPositions[2][0], col + self.adjacentPositions[2][1])) and update == "updating":
                connections.append("left")
            if (cells[0] == (row + self.adjacentPositions[3][0], col + self.adjacentPositions[3][1]) or cells[1] == (row + self.adjacentPositions[3][0], col + self.adjacentPositions[3][1])) and update == "updating":
                connections.append("right")
            #Determine the type of turn based on its connections
            if "up" in connections and "left" in connections:
                return "turn", 0
            elif "up" in connections and "right" in connections:
                return "turn", 270
            elif "down" in connections and "left" in connections:
                return "turn", 90
            elif "down" in connections and "right" in connections:
                return "turn", 180
        #Handle the 'drawing' mode by setting the neighbour appropriately
        if update == "drawing":
            if isinstance(neighbourToCCell, list) and len(neighbourToCCell) > 0 and isinstance(neighbourToCCell[0], tuple):
                neighbour = neighbourToCCell[0]  # Access the tuple
            elif isinstance(neighbourToCCell, tuple):
                neighbour = neighbourToCCell  # Directly assign the tuple
            update = "updating" #switch to the updating mode
        if neighbourToCCell is not None and (self.lastCell == (currentCell[0], currentCell[1]+1) or self.lastCell == (currentCell[0], currentCell[1]-1) or self.lastCell == (currentCell[0]+1, currentCell[1]) or self.lastCell == (currentCell[0]-1, currentCell[1])):
            #if self.lastCell not in self.graph.lockedCells:
            neighbour = self.lastCell
        else:
            if isinstance(neighbourToCCell, list) and len(neighbourToCCell) > 0 and isinstance(neighbourToCCell[0], tuple):
                neighbour = neighbourToCCell[0]  # Access the tuple
            elif isinstance(neighbourToCCell, tuple):
                neighbour = neighbourToCCell  # Directly assign the tuple    
        if neighbour is not None:
            if neighbour[1] == currentCell[1] +1: #neighbour is to right 
                if update == "placing":  
                    return "straight", 180
                elif update == "updating": 
                    if currentAngle == 0:
                        return "straight", 0
                    elif currentAngle == 180:
                        return "straight", 180
            
            # Compare the positions and determine the orientation
            if neighbour[0] == currentCell[0] + 1: #neighbour is below
                if update == "placing":
                    return "straight", 270
                elif update == "updating":
                    return "straight", 90
                
            
            if neighbour[1] == currentCell[1] -1: #neighbour is to left
                if update == "placing":
                    return "straight", 0
                elif update == "updating":
                    return "straight", 180
            
            if neighbour[0] == currentCell[0] -1: #neighbour is up
                if update == "placing":
                    return "straight", 90
                elif update == "updating":
                    return "straight", 270

        # Default return value if no other conditions are met
        return "straight", 0
    
    def getAffectedCells(self, outerCell):
        affectedCells = []
        # Determine the range of cells affected by the road segment
        cellID = self.interpret_lgrid_as_vgrid(outerCell)
        # Assuming road segments span across 2 cells horizontally
        for dx in range(2):  # Covers two cells horizontally
            for dy in range(2):  # Covers two cells vertically
                affectedCells.append((cellID[0] + dx, cellID[1] + dy))
        
        
        
        return affectedCells
    
    def createLaneEdges(self, roadType, outerCell, angle):
        #Get all the cells affected by a given road piece
        affectedCells = self.getAffectedCells(outerCell)
        if roadType == "straight": #Handles straight road type
            if angle == 0: #create edges based on orientation of the road angle
                self.graph.addEdge("logic", affectedCells[0], affectedCells[1], lane = 0)
                self.graph.addEdge("logic", affectedCells[3], affectedCells[2], lane = 1)
            elif angle == 90:
                self.graph.addEdge("logic", affectedCells[1], affectedCells[3], lane = 0)
                self.graph.addEdge("logic", affectedCells[2], affectedCells[0], lane = 1)
            elif angle == 180:
                self.graph.addEdge("logic", affectedCells[3], affectedCells[2], lane = 0)
                self.graph.addEdge("logic", affectedCells[0], affectedCells[1], lane = 1)
            elif angle == 270:
                self.graph.addEdge("logic", affectedCells[2], affectedCells[0], lane = 0)
                self.graph.addEdge("logic", affectedCells[1], affectedCells[3], lane = 1)
            #Define adjacent positions for the neighbour checks
            self.adjacentPositions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
            for cell in affectedCells:
                for pos in self.adjacentPositions:
                    neighbor = (cell[0] + pos[0], cell[1] + pos[1])
                   
                    
                
                    #Checks if the neighbour is outside the affected cells but still exists in the graph
                    if neighbor not in affectedCells and neighbor in self.graph.LogicAdjacencyList:
                        if (angle == 0 and (neighbor == (cell[0],cell[1]+1) or neighbor == (cell[0],cell[1]-1))) or (angle == 90 and (neighbor == (cell[0]+1,cell[1]) or neighbor == (cell[0]-1,cell[1])) or (angle == 180 and (neighbor == (cell[0],cell[1]+1) or neighbor == (cell[0],cell[1]-1))) or (angle == 270 and (neighbor == (cell[0]+1,cell[1]) or neighbor == (cell[0]-1,cell[1])))):
                            #Determines the lane value based on the current cell and orientation
                            laneValue = next(
                            (lane for lane, edges in self.graph.lanes.items() 
                            for (start, end) in edges
                            if end == cell or start == cell), 
                            None
                        )        
                            #Adds edges based on lane value and position relative to the neighbour               
                            if laneValue == 0:
                                #Handles connections for lane 0
                                if neighbor == (cell[0] + self.adjacentPositions[0][0],cell[1] + self.adjacentPositions[0][1]) or neighbor == (cell[0] + self.adjacentPositions[2][0], cell[1] + self.adjacentPositions[2][1]): #above or left
                                    if angle == 180:
                                        self.graph.addEdge("logic", cell, neighbor, lane = 0)
                                    if angle == 90:
                                        self.graph.addEdge("logic", neighbor, cell, lane = 0)
                                    if angle == 270:
                                        self.graph.addEdge("logic", cell, neighbor, lane = 0)
                                    elif angle == 0:
                                        self.graph.addEdge("logic", neighbor, cell, lane = 0)
                                elif neighbor == (cell[0] + self.adjacentPositions[1][0], cell[1] + self.adjacentPositions[1][1]) or neighbor == (cell[0] + self.adjacentPositions[3][0], cell[1] + self.adjacentPositions[3][1]): #below or right
                                    if angle == 90:
                                        self.graph.addEdge("logic", cell, neighbor, lane = 0)
                                    if angle == 270:
                                        self.graph.addEdge("logic", neighbor, cell, lane = 0)
                                    elif angle == 0:
                                        self.graph.addEdge("logic", cell, neighbor, lane = 0)
                                    if angle == 180:
                                        self.graph.addEdge("logic", neighbor, cell, lane = 0)
                                        
                                
                            elif laneValue == 1:
                                #Handles connections for lane 1
                                if neighbor == (cell[0] + self.adjacentPositions[0][0],cell[1] + self.adjacentPositions[0][1]) or neighbor == (cell[0] + self.adjacentPositions[2][0], cell[1] + self.adjacentPositions[2][1]):
                                    if angle == 180:
                                        self.graph.addEdge("logic", neighbor, cell, lane = 1)
                                    if angle == 90:
                                        self.graph.addEdge("logic", cell, neighbor, lane = 1)
                                    if angle == 270:
                                        self.graph.addEdge("logic", neighbor, cell, lane = 1)
                                    elif angle == 0:
                                        self.graph.addEdge("logic", cell, neighbor, lane = 1)
                                elif neighbor == (cell[0] + self.adjacentPositions[1][0], cell[1] + self.adjacentPositions[1][1]) or neighbor == (cell[0] + self.adjacentPositions[3][0], cell[1] + self.adjacentPositions[3][1]): #below or right
                                    if angle == 90:
                                        self.graph.addEdge("logic", neighbor, cell, lane = 1)
                                    if angle == 270:
                                        self.graph.addEdge("logic", cell, neighbor, lane = 1)
                                    elif angle == 0:
                                        self.graph.addEdge("logic", neighbor, cell, lane = 1)
                                    if angle == 180:
                                        self.graph.addEdge("logic", cell, neighbor, lane = 1)
                            
                            elif laneValue == None:
                                #adds default edges for junction cells
                                if self.graph.roadCells[neighbor][0] == 'junc':
                                    self.graph.addEdge('Logic', neighbor, cell, None)
                                                              
        elif roadType == "turn": #Handles turn road type
            #handles connections for an orientation of 0 degrees
            if angle == 0:
                neighbour = (affectedCells[1][0]-1, affectedCells[1][1])
                #gets the lane value
                laneValue = next(
    (lane for lane, edges in self.graph.lanes.items() 
     for (start, end) in edges
     if end == neighbour or start == neighbour), 
    None
)
                self.graph.addEdge("logic",neighbour, affectedCells[1], 1 if laneValue == 1 else 0)
                self.graph.addEdge("logic",affectedCells[1], affectedCells[3],1 if laneValue == 1 else 0)
                self.graph.addEdge("logic", affectedCells[3], affectedCells[2], 1 if laneValue == 1 else 0)
                self.graph.addEdge("logic", affectedCells[2], (affectedCells[2][0], affectedCells[2][1] -1), 1 if laneValue == 1 else 0)
                self.graph.addEdge("logic", (affectedCells[0][0], affectedCells[0][1]-1), affectedCells[0], 0 if laneValue == 1 else 1)
                self.graph.addEdge("logic", affectedCells[0], (affectedCells[0][0]-1, affectedCells[0][1]), 0 if laneValue == 1 else 1)
            #handles connections for an orientation of 270 degrees    
            if angle == 270:
                 neighbour = (affectedCells[3][0], affectedCells[3][1]+1)
                 laneValue = next(
    (lane for lane, edges in self.graph.lanes.items() 
     for (start, end) in edges
     if end == neighbour or start == neighbour), 
    None
)
                 self.graph.addEdge("logic", neighbour, affectedCells[3], 0 if laneValue == 0 else 1)
                 self.graph.addEdge("logic", affectedCells[3], affectedCells[2], 0 if laneValue == 0 else 1)
                 self.graph.addEdge("logic", affectedCells[2], affectedCells[0], 0 if laneValue == 0 else 1)
                 self.graph.addEdge("logic", affectedCells[0], (affectedCells[0][0]-1, affectedCells[0][1]), 0 if laneValue == 0 else 1)
                 self.graph.addEdge("logic", (affectedCells[1][0]-1, affectedCells[1][1]), affectedCells[1], 1 if laneValue == 0 else 0)
                 self.graph.addEdge("logic", affectedCells[1], (affectedCells[1][0], affectedCells[1][1]+1), 1 if laneValue == 0 else 0)
            #handles connections for an orientation of 180 degrees   
            if angle == 180:
                neighbour = (affectedCells[2][0]+1, affectedCells[2][1])
                laneValue = next(
    (lane for lane, edges in self.graph.lanes.items() 
     for (start, end) in edges
     if end == neighbour or start == neighbour), 
    None
)
                self.graph.addEdge("logic", neighbour, affectedCells[2], 0 if laneValue == 0 else 1)
                self.graph.addEdge("logic", affectedCells[2], affectedCells[0], 0 if laneValue == 0 else 1)
                self.graph.addEdge("logic", affectedCells[0], affectedCells[1], 0 if laneValue == 0 else 1)
                self.graph.addEdge("logic", affectedCells[1], (affectedCells[1][0], affectedCells[1][1]+1), 0 if laneValue == 0 else 1)
                self.graph.addEdge("logic", (affectedCells[3][0], affectedCells[3][1]+1), affectedCells[3], 1 if laneValue == 0 else 0)
                self.graph.addEdge("logic", affectedCells[3], (affectedCells[3][0]+1, affectedCells[3][1]), 1 if laneValue == 0 else 0)
            #handles connections for an orientation of 90 degrees
            if angle == 90:
                neighbour = (affectedCells[2][0]+1, affectedCells[2][1])
                laneValue = next(
    (lane for lane, edges in self.graph.lanes.items() 
     for (start, end) in edges
     if end == neighbour or start == neighbour), 
    None
)
                self.graph.addEdge("logic", neighbour, affectedCells[2], 1 if laneValue == 1 else 0)
                self.graph.addEdge("logic", affectedCells[2], (affectedCells[2][0], affectedCells[2][1]-1), 1 if laneValue == 1 else 0)
                self.graph.addEdge("logic", (affectedCells[0][0], affectedCells[0][1]-1), affectedCells[0], 0 if laneValue == 1 else 1)
                self.graph.addEdge("logic", affectedCells[0], affectedCells[1], 0 if laneValue == 1 else 1)
                self.graph.addEdge("logic", affectedCells[1], affectedCells[3], 0 if laneValue == 1 else 1)
                self.graph.addEdge("logic", affectedCells[3], (affectedCells[3][0]+1, affectedCells[3][1]), 0 if laneValue == 1 else 1)
                
        elif roadType == "junc": #Handles junction road type
            #creates bidirectional edges for all neighbouring cells in a junction
            for cell in affectedCells:
                for pos in self.adjacentPositions:
                    neighbour  = (cell[0] + pos[0], cell[1] + pos[1])
                    if neighbour in affectedCells:
                        self.graph.addEdge("logic", cell, neighbour, None)
                             
    def updateGraphEdges(self,roadType,outerCell,angle):
        affectedCells = self.getAffectedCells(outerCell) #finds cell affected by the (larger) road cell
        for cell in affectedCells:
            self.graph.removeEdge("logic", cell) #removes any previous connections to the inner cells
        self.createLaneEdges(roadType,outerCell,angle) #recreates the new connections
            
    def checkTurningPiece(self,cell):
        neighbours = []
        neighbourCount = 0
        hasHorizontalNeighbor = False
        hasVerticalNeighbor = False
        row, col = cell #unpack the row and column of the cell
        for pos in self.adjacentPositions: #iterate through the adjacent positions to find neighbours
            neighbour = (row + pos[0], col + pos[1])  #calculate the neighbouring cells position
            if neighbour in self.graph.adjacencyList: #check if the neighbour exists in the graphs adjacency list
                #checks if the neighbour is either connected only to this cell or is isolated
                if self.graph.adjacencyList[neighbour] == [cell] or self.graph.adjacencyList[neighbour] == []:
                    #increment counter and add neighbour to the list
                    neighbourCount +=1
                    neighbours.append(neighbour)
                    if pos in [(-1, 0), (1, 0)]:  # Vertical neighbors
                        hasVerticalNeighbor = True
                    if pos in [(0, -1), (0, 1)]:  # Horizontal neighbors
                        hasHorizontalNeighbor = True
        if neighbourCount > 2: #more than 2 is a junction not a neighbour
            return False
        if hasHorizontalNeighbor == True and hasVerticalNeighbor == True: #if it has both horizontal and vertical neighbours, it forms a turn
            return True , neighbours #returns True with a list of the neighbours
        else:
            return False, None #if not return false
                
    def updateNeighbours(self, cell, currentAngle):
        row, col = cell
        for pos in self.adjacentPositions: #iterate over all adjacent positions to find the neighbours
            neighbour = (row + pos[0], col + pos[1])
            if neighbour in self.graph.adjacencyList: #checks if the neighbour is in the graphs 
                if self.graph.adjacencyList[neighbour] == [cell]:
                    neighbourPos = self.VgridCoords[neighbour[0]][neighbour[1]] #gets the visual grid coordinates of the neighbour
                    # Determine the road type and angle of the neighbour if its not a junction
                    if self.graph.roadCells[neighbour][0] != 'junc':
                        roadType, angle = self.roadOrientation(self.graph.adjacencyList, neighbour, currentAngle, "updating")
                        self.graph.roadCells[neighbour] = roadType, angle #update the road type and angle for this neighbour
                        self.updateGraphEdges(roadType, neighbour, angle) #updates the graph edges for the neighbour based on its road type and angle
                        if roadType in self.roadImages:
                            roadImage = self.roadImages[roadType]
                            # If the neighbour's angle is different from the expected angle
                            if angle != currentAngle and roadType == "straight":
                                # Determine the correct orientation for the neighbour
                                newAngle = currentAngle if abs(currentAngle - angle) == 90 else angle
                                roadImage = pygame.transform.rotate(roadImage, newAngle)
                                    
                            # Scale the road image to fit the cell size
                            roadImage = pygame.transform.scale(roadImage, (self.roadSize, self.roadSize))
                            # Clear the previous image at this position (if necessary)
                            self.window.fill((0, 0, 0), (neighbourPos[0], neighbourPos[1], self.roadSize, self.roadSize))
                            # Draw the updated road image onto the window
                            self.window.blit(roadImage, (neighbourPos[0], neighbourPos[1]))
                            if roadType == "turn":
                                self.updateGraphEdges(roadType, neighbour, angle)
                            
    def placeRoad(self):
        row = (self.mouseY - 40) // (self.roadSize)
        col = (self.mouseX - 40) // (self.roadSize)
        cellID = (row, col)
        
        if cellID not in self.graph.roadCells: #checks if the cell is not already a road cell
        
            if cellID != self.lastCell: #checks if the current cell isnt the last cell
                self.graph.addNode(cellID) #add the new cell as a road cell in the graph
                self.adjacentPositions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
                for pos in self.adjacentPositions: #iterate over all the possible neighbours
                    neighbour = (row + pos[0], col + pos[1])
                    if neighbour in self.graph.adjacencyList:
                        if not self.graph.adjacencyList[neighbour] and self.graph.roadCells[neighbour][0] != 'junc': #checks if there is no value associated with the neighbour
                            self.graph.addEdge("visual", neighbour, cellID, lane = 1) #adds a connection from the neighbour to the cell if the neighbour has no connection
                        elif self.graph.roadCells[neighbour][0] == 'junc': #if its a junction add a bidirectional connection
                            self.graph.addEdge("visual", neighbour, cellID, None)
                            self.graph.addEdge("visual", cellID, neighbour, None)
                        
                
                        
                # Place road in the current cell
                self.placeRoadInCell(cellID)
                           
    def placeRoadInCell(self, cellID):
        row, col = cellID
        cellPos = self.VgridCoords[row][col] #get the coordinates of the cell
        if self.isJunction is not True: #if its not a junction find the cells roadtype and orientation
            roadType, angle = self.roadOrientation(self.graph.adjacencyList, cellID, None, "placing")
        if self.isJunction == True: #if its a junction the angle is irrelevant
            roadType, angle = "junc", 0
        
        if roadType in self.roadImages:
            roadImage = self.roadImages[roadType] #gets the image corresponding to the road's road type
            if angle != 0: #rotates the image based on its angle
                roadImage = pygame.transform.rotate(roadImage, angle) 
            scaledSize = (self.roadSize, self.roadSize)
            roadImage = pygame.transform.scale(roadImage, scaledSize) #scales the image to match the road size
            self.window.blit(roadImage, (cellPos[0], cellPos[1]))
            self.graph.roadCells[cellID] = roadType, angle #updates the road's type and angle in the roadCells list
         # Determine cells affected by road placement
        self.createLaneEdges(roadType, cellID, angle) #creates the lane edges for the road cell
        self.lastCell = cellID
        self.updateNeighbours(cellID, angle) #updates any neighbours to this cell
        
       
    def deleteRoad(self):
        row = (self.mouseY - 40) // self.roadSize #calculte the row based on the mouse's Y coordiante
        col = (self.mouseX - 40) // self.roadSize #calculate the column based on the mouse's X coordinate
        cellID = (row, col)

        if cellID in self.graph.adjacencyList:
            for neighbour in self.graph.adjacencyList[cellID]:
                # Ensure cellID is in the neighbor's adjacency list before attempting to remove it
                if cellID in self.graph.adjacencyList.get(neighbour, []):
                    self.graph.adjacencyList[neighbour].remove(cellID)
            del self.graph.roadCells[cellID]
            
            affectedCells =self.getAffectedCells(cellID)
            for cell in affectedCells: #removes all edges that were interconnected inside the cell
                self.graph.removeEdge("logic", cell)
                
        # Finally, remove the cellID from the adjacency list
            del self.graph.adjacencyList[cellID]
            cellPos = self.VgridCoords[row][col] #find the position of the cell in the grid
            pygame.draw.rect(self.window, (0, 0, 0), (cellPos[0], cellPos[1], self.roadSize, self.roadSize)) #redraw a the backround over the cell position

    def placeJunction(self):
        row = (self.mouseY - 40) // (self.roadSize)
        col = (self.mouseX - 40) // (self.roadSize)
        cellID = (row, col) #finds the cell the mouse is over
        
        if cellID not in self.graph.roadCells: #if the current cell does not already have road in it
            if cellID != self.lastCell: #if the cell isnt the same as the one in the last input
                self.isJunction = True
                self.graph.addNode(cellID) #add the junction as a node to the graph
                self.adjacentPositions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
                for pos in self.adjacentPositions: #iterate over every adjacent position
                    neighbour = (row + pos[0], col + pos[1]) #calculate the neighbours position
                    if neighbour in self.graph.adjacencyList: #if the neighbour is in the adjacency list (i.e has road in it)
                        self.graph.addEdge("visual", cellID, neighbour, None)  #add an edge both ways due to the junction being bidirectional
                        self.graph.addEdge("visual", neighbour, cellID, None)
                cellPos = self.VgridCoords[cellID[0]][cellID[1]] #find the coordinates of the cell
                self.placeRoadInCell(cellID) #place the road in the cell
                trafficLight = TrafficLight(cellID, cellPos,(cellPos[0], cellPos[1] + self.roadSize)) #create an instance of the traffic light class and place it over the junction
                self.lights.append(trafficLight) #add the traffic lights to the list
                self.isJunction = None
    
    def scheduleTimer(self):
        if self.timer: #check if a timer already exists
            self.timer.cancel() #if a timer already exists, cancel it to prevent multiple timers
        self.timer = threading.Timer(self.InflowRate, self.startCarMovement) #create a new timer that will execute the 'startCarMovement' function after the given time
        self.timer.start() #start the timer

    def simulationLoop(self):
        run = True #set the simulation to run and initialise mouse dragging
        mouseDragging = False
        self.timerActive = False
        lastTime = pygame.time.get_ticks() #get initial time to calculate elapsed time
        
        while run:
            currentTime = pygame.time.get_ticks()  # Get the current time
            deltaTime = (currentTime - lastTime) / 1000.0  # Time elapsed in seconds
            lastTime = currentTime #used to make car updates independant of framerate
            self.clock.tick(60)  # Limit the framerate
            if self.simulationActive:
                if not self.timer or not self.timer.is_alive():
                    # Start the timer if it's not running
                    self.scheduleTimer()
            else:
                if self.timer and self.timer.is_alive():
                    # Cancel the timer if it's running
                    self.timer.cancel()
            run, mouseDragging = self.handleEvents(mouseDragging) #handle user inputs and events
            if mouseDragging == False: #if the mouse is not dragging, lock the cells to finalise their state
                self.graph.lockCells()
            
            self.updateSimulation(deltaTime) #update the simulation state (car movement)  
            self.renderScreen() #redraw the elements to screen
            self.root.update()  # Updates the main tkinter window

        pygame.quit() #Exit the simulation
        self.root.quit()

    def handleEvents(self, mouseDragging):
        run = True
        for event in pygame.event.get(): #iterate through all events in the event queue
            if event.type == pygame.QUIT: #handles the quit event by setting run to false to exit the loop
                run = False
            #handles mouse button press events
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouseDragging = self.handleMouseDown(event, mouseDragging) #update mouse dragging state
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    mouseDragging = False #stop dragging when left mouse button is released
            elif event.type == pygame.MOUSEMOTION:
                if mouseDragging: #if the mouse is dragging then handle the dragging behaviour
                    self.handleMouseMotion(event)

        return run, mouseDragging

    def handleMouseDown(self, event, mouseDragging):
        for button in self.buttons: #iterates through all buttons and deals with their events, allowing buttons to respond to clicks
            button.buttonEvent(event)
        if event.button == 1: #if the left mouse button is pressed
            mouseDragging = True #set mouse dragging to true since that is the first step to drag-clicking
            self.mouseX, self.mouseY = event.pos #record the current mouse position
            if self.isMouseInGrid(): #if the mouse is in the grid
                self.getCell() #get the cell its hovering over
                if not self.simulationActive: #call the specific function depending on which state is active
                    if self.placeRoadMode: #for example, if the place road mode is actice and they click on a cell, call the place road function for that cell
                        self.placeRoad()
                    elif self.deleteRoadMode:
                        self.deleteRoad()
                    elif self.juncMode:
                        self.placeJunction()
        return mouseDragging #return mouse dragging to indicate whether mouse dragging is in progress

    def handleMouseMotion(self, event):
        self.mouseX, self.mouseY = event.pos #get the current position of the mouse
        if self.isMouseInGrid(): #if the mouse is in the grid
            self.getCell() #get the current cell the mouse is hovering over
            if not self.simulationActive: #if the simulation isnt running call the correct function based on which state is active
                if self.placeRoadMode:
                    self.placeRoad()
                elif self.deleteRoadMode:
                    self.deleteRoad()

    def isMouseInGrid(self): #checks if the mouse is in the bounds of the grid coordinates
        return (self.mouseX > 40 and self.mouseX < (40 + (self.cellSize * self.gridSize)) and
                self.mouseY > 40 and self.mouseY < (40 + (self.cellSize * self.gridSize)))

    def updateSimulation(self, deltaTime): #calls the 'moveCars' function to update the positions of all the cars
        self.moveCars(deltaTime)

    def renderScreen(self):
        self.window.fill((0, 0, 0))  # Fill/clear the screen
        self.Draw()  # Draw static elements like grid and buttons
        self.drawCars()  # Draw the cars
        for light in self.lights:
            light.draw(self.window) #redraws each traffic light
        self.updateGameScreen()  # Update the game screen

    def interpret_lgrid_as_vgrid(self, lgridPosition): #Convert LGridCoords position to VGridCoords by scaling the interpretation.
        scaleFactor = 2  # Define scale factor to convert LGrid to VGrid coordinates
        x, y = lgridPosition
        return (x * scaleFactor, y * scaleFactor)
    
    def interpret_vgrid_as_lgrid(self, vgridPosition): #Convert LGridCoords position to VGridCoords by scaling the interpretation. 
        scaleFactor = 2  # Define scale factor to convert LGrid to VGrid coordinates
        x, y = vgridPosition
        return (math.floor(x / scaleFactor), math.floor(y / scaleFactor))

    def is_position_in_vgrid(self, vgridPosition): #Function to check if a position is within a certain range of the VGrid.
        maxX, maxY = 40, 40  # Example maximum bounds
        x, y = vgridPosition
        return 0 <= x < maxX and 0 <= y < maxY

    def createLGrid(self): #creates the grid by calculating and storing the coordinates for each cell
        x = 40
        y = 40
        self.LgridCoords = []
        for i in range(self.gridSize):
            rowX = []  # create a temporary array that stores the coordinates of a row of the grid, then resets after each iteration
            for j in range(self.gridSize):
                rowX.append((x, y))  # appends the x and y values in their own brackets to row x
                x += self.cellSize  # adds cell size to the x coord
            self.LgridCoords.append(rowX)  # after all cells of the row have been appended it appends the whole row to the main array
            x = 40  # resets the x coord to the starting position for the next row
            y += self.cellSize  # adds the cell size to the starting y coord for the next row

    def createVGrid(self): #creates the grid by calculating and storing the coordinates for each cell
        x = 40
        y = 40
        self.VgridCoords = []
        for i in range(self.gridSize//2):
            rowX = []  # create a temporary array that stores the coordinates of a row of the grid, then resets after each iteration
            for j in range(self.gridSize//2):
                rowX.append((x, y))  # appends the x and y values in their own brackets to row x
                x += (self.roadSize)  # adds cell size to the x coord
            self.VgridCoords.append(rowX)  # after all cells of the row have been appended it appends the whole row to the main array
            x = 40  # resets the x coord to the starting position for the next row
            y += (self.roadSize)  # adds the cell size to the starting y coord for the next row

    def loadImage(self, path, size):
        try:
            img = pygame.image.load(path).convert_alpha() #attempt to load the image from the specified file path
            img = pygame.transform.scale(img, size) #scale the image to the specified size
            return img #return the image
        except pygame.error as e: #if an error occurs create and return a blank surface
            return pygame.Surface(size, pygame.SRCALPHA)

    def Draw(self):
        #Draw the grid on the window
        for row in self.VgridCoords: #iterate through each row of the grid
            for col in row: #iterate through each column in the row
                pygame.draw.rect(self.window, (150, 150, 150), (col[0], col[1], self.roadSize, self.roadSize), 1) #draw a rectangle for each cell in the grid    
        for cell in self.graph.roadCells: #iterate through each key in the road cells dictionary
            cellPos = self.VgridCoords[cell[0]][cell[1]] #get tje position of each cell
            #get the data for each cell in the dictionary, and use that to redraw it to the screen
            roadInfo = self.graph.roadCells[cell] 
            roadImage = self.roadImages[roadInfo[0]]
            roadAngle = roadInfo[1]
            roadImage = pygame.transform.rotate(roadImage, roadAngle)
            roadImage = pygame.transform.scale(roadImage, (self.roadSize, self.roadSize))
            self.window.blit(roadImage, (cellPos[0], cellPos[1])) #draw the road image onto the window at the cells position
    
        #draw each button to the window
        for button in self.buttons:
            button.draw(self.window, (0,0,0))
        
 
class TrafficLight:
    def __init__(self, cellID, upDownPositions, leftRightPositions): #initialise the traffic lights attributes
        self.cellID = cellID
        self.upDownPositions = upDownPositions  # List of (x, y) tuples for up-down lights
        self.leftRightPositions = leftRightPositions  # List of (x, y) tuples for left-right lights
        self.greenTime = 4000 #define the duration (in milliseconds) for each phase of the traffic light
        self.yellowTime = 4000
        self.redTime = 4000
        self.upDownState = "red"  #Set the initial states of the traffic lights
        self.leftRightState = "red"
        self.updateTime = pygame.time.get_ticks() #get the current time in milliseconds

    
    def updateJunctionLights(self):
        currentTime = pygame.time.get_ticks() #gets the current time
        cycleTime = self.greenTime + self.yellowTime + self.redTime + self. yellowTime #total time for one full traffic cycle
        phaseDuration = cycleTime / 4 #divide cycle into 4 equal phases
        currentCycle = (currentTime - self.updateTime) % cycleTime #get elapsed time since last cycle's start
        phase = int(currentCycle // phaseDuration) #determine current phase based on elapsed time 
        #update traffic lights based on current phase
        if phase == 0:
            self.upDownState = 'green'
            self.leftRightState = 'red'
        elif phase == 1:
            self.upDownState = 'yellow'
            self.leftRightState = 'yellow'
        elif phase == 2:
            self.upDownState = 'red'
            self.leftRightState = 'green'
        elif phase == 3:
            self.upDownState = 'yellow'
            self.leftRightState = 'yellow'
        
        # Calculate the total cycle time

    def draw(self, screen):
        self.updateJunctionLights() #update the lights colour before drawing them
        # Draw up-down lights
        color1 = (255, 0, 0) if self.upDownState == "red" else (0, 255, 0) if self.upDownState == "green" else (255, 255, 0)
        pygame.draw.circle(screen, color1, self.upDownPositions, 2.5)

        # Draw left-right lights
        color2 = (255, 0, 0) if self.leftRightState == "red" else (0, 255, 0) if self.leftRightState == "green" else (255, 255, 0)
        pygame.draw.circle(screen, color2, self.leftRightPositions, 2.5)

 
class Car:
    def __init__(self, path, speed, LgridCoords, size, simulation, graph):
        self.simulation = simulation #store instances of the simulation and graph class for interaction
        self.graph = graph
        self.path = path #path that car follows
        self.speed = speed
        self.LgridCoords = LgridCoords
        self.positionIndex = 0
        self.width, self.height = size  # Store original dimensions
        self.startPos = LgridCoords[path[0][0]][path[0][1]] #gets the coordinates of the start position of the car 
        self.rect = pygame.Rect(self.startPos[0], self.startPos[1], self.width, self.height)  # Use pygame.Rect to represent the car
        self.moving = True
        self.angle = 0  # Initialize angle attribute
        self.stoppingAtJunction = False
        self.carAhead = False
        self.laneValue = None
        self.maxSpeed = 60
    
    def move(self, deltaTime):
        carAhead = self.checkCollision(deltaTime) #check if there is a car ahead and handle collision detection
        self.checkRoad(deltaTime, carAhead) #update the road interaction based on if theres a car ahead

        if self.speed != 0: #only move if the car has a non-zero
                
            if self.moving and self.positionIndex < len(self.path) - 1:#if the car is moving and the car hasnt reached the end of the path
                startPos = self.LgridCoords[self.path[self.positionIndex][0]][self.path[self.positionIndex][1]] #finds the current coordinates that the car is on
                endPos = self.LgridCoords[self.path[self.positionIndex + 1][0]][self.path[self.positionIndex + 1][1]] #finds the coordinates of the next cell it has to move to
                x1, y1 = startPos
                x2, y2 = endPos
                direction = (x2 - x1, y2 - y1)
                length = math.sqrt(direction[0] ** 2 + direction[1] ** 2) #calculate distance between current and next position
                direction = (direction[0] / length, direction[1] / length)

                newPosition = (self.rect.x + direction[0] * self.speed * deltaTime, #multiplying by deltatime (time since last update) means the cars speed is indepependant of framerate
                            self.rect.y + direction[1] * self.speed * deltaTime)
                #if the car is close enough to the next position, update its index and move it to the next position
                if abs(newPosition[0] - x2) < (self.speed * deltaTime) and abs(newPosition[1] - y2) < (self.speed * deltaTime):
                    self.positionIndex += 1
                    if self.positionIndex < len(self.path) - 1:
                        self.rect.topleft = (x2,y2)
                    else: #if at the final position, stop the car and remove it from the simulation
                        self.rect.topleft = endPos
                        self.moving = False
                        self.simulation.cars.remove(self)
                else: #updates the car's position
                    self.rect.topleft = newPosition

                # Calculate rotation angle based on direction
                if direction[0] == 0:  # Vertical movement
                    if direction[1] > 0:  # Moving downwards
                        self.angle = 90
                    elif direction[1] < 0:  # Moving upwards
                        self.angle = 270
                elif direction[1] == 0:
                    if direction[0] > 0: #moving right
                        self.angle = 0
                    elif direction[0] < 0:
                        self.angle = 180 #moving left
                
                else:  #Default horizontal movement angle
                    self.angle = 0  # Default horizontal angle
            cell = (self.path[self.positionIndex][0], self.path[self.positionIndex][1]) #update lane value bassed on current cell the car is in
            self.laneValue = next( #look for the next lane associated with the current cell
        (lane for lane, edges in self.graph.lanes.items() 
        for (start, end) in edges
        if end == cell or start == cell), 
        None
    )       
            
    def checkCollision(self, deltaTime):
        followingDistance = 5 #set a following distance to check for collisions within this range
        for i in range(1, followingDistance): #loop through the path for the range of the following distance
            futureIndex = self.positionIndex + i #get the index of this future cell
            if futureIndex < len(self.path): #if the future cell is still within the path limit
                futureCell = self.path[futureIndex] #get the cell at the future index
                futurePos = ( #get the coordinates of the cell
    self.LgridCoords[futureCell[0]][futureCell[1]][0] + self.simulation.cellSize / 2, 
    self.LgridCoords[futureCell[0]][futureCell[1]][1] + self.simulation.cellSize / 2
)
                #iterates through every car currently in the simulation
                for car in self.simulation.cars: #checks if the car collides with the future position and is on the same lane
                    if car.rect.collidepoint(futurePos) and car != self and car.laneValue == self.laneValue:
                        if i == 1: #if i is 1 then the car is directly infront so it stops immediately
                            self.speed = 0
                            return True #returns true to indicate collision
                        self.calculateAcceleration(None, self.path, 'car', deltaTime, futurePos, futureIndex, car)
                        return True #also returns true to indicate collision
        return False #no collision detected
                
    def checkRoad(self, deltaTime, carAhead):
        lookaheadDistance = 5  # Number of cells to check ahead
        minTurnSpeed = 20  # Minimum speed to slow down for turns/junctions
        isTurnAhead = False  # Start by assuming there is no turn or junction ahead
        targetSpeed = self.maxSpeed  # Use a multiplier of the speed to look a certain distance ahead to check for any cars
        
        for i in range(1, lookaheadDistance + 1):  # Loop through the cells from 1 to `lookaheadDistance` to check for upcoming turns or junctions
            futurePositionIndex = self.positionIndex + i
            if futurePositionIndex < len(self.path):  # Ensure we're not looking beyond the path length
                futurePosition = self.simulation.interpret_vgrid_as_lgrid(self.path[futurePositionIndex])  # Gets the larger cell its in to check its roadtype
                roadType = self.graph.roadCells[futurePosition][0]
                if roadType == 'junc':
                    distanceToJunction = i  # Distance from the car to the junction
                    colour = self.isLightGreen(self.simulation.lights, futurePosition, futurePositionIndex) #checks colour of the approaching traffic light
                    if (colour == 'red' or colour == 'yellow') and carAhead == False: #if the light is not green then handle the deceleration
                        if distanceToJunction <= 2: #Changing this value alters the behaviour of the cars acceleration to the junction
                            
                            self.calculateAcceleration(distanceToJunction, self.path, "stop", deltaTime, futurePosition, futurePositionIndex, None) #call it with 'stop' for a more immediate deceleration
                        else:
                         
                            self.calculateAcceleration(distanceToJunction, self.path, "slow", deltaTime, futurePosition, futurePositionIndex, None) #call it with 'slow' for a more gradual deceleration
                        
                    else: #if the light is green then check for collisions and begin to move again
                        if self.isLightGreen(self.simulation.lights, futurePosition, futurePositionIndex) != 'yellow' and self.isLightGreen(self.simulation.lights, futurePosition, futurePositionIndex) != 'red':
                            self.stoppingAtJunction = False
                            junctionStop = False  # Reset the junction stop flag so we can start moving
                            carAhead = self.checkCollision(deltaTime)
                            if self.speed == 0:
                                self.speed = 15 #give it an initial speed if it is completely stopped at the lights
                            self.applyAcceleration(distanceToJunction, 120, False, 40, None, False, False, deltaTime, futurePosition, futurePositionIndex) #apply acceleration for movement beyond junction
                    return distanceToJunction
                elif roadType == 'turn':
                    isTurnAhead = True
                    distanceToTurn = i #store the distance to the turn
                    targetSpeed = minTurnSpeed + (distanceToTurn * 10)  # Speed increases the farther the turn is
                    self.applyAcceleration(distanceToTurn, self.maxSpeed, isTurnAhead, targetSpeed, None, False, False, deltaTime, futurePosition, futurePositionIndex) #apply acceleration based on how far away the turn is 
                    return distanceToTurn
                elif roadType == 'straight' and carAhead == False and i == lookaheadDistance: #apply acceleration if the road is straight and there is no immediate reason to stop
                    self.applyAcceleration(5, targetSpeed, False, self.maxSpeed, None, False, False, deltaTime, futurePosition, futurePositionIndex)
                  
    def calculateAcceleration(self, distanceToJunction, path, type, deltaTime, futurePosition, futureIndex, car):
        #initialise values to be used in program
        currentSpeed = self.speed
        decelerationRate = 0
        #if the car needs to stop and is approaching a junction
        if type == "stop" and distanceToJunction is not None:
            targetSpeed = 0 #aiming to stop before junction

            if currentSpeed > 0 and distanceToJunction > 0: 
                # Calculate deceleration based on distance to the junction
                decelerationRate = -(currentSpeed ** 2 / (2 * distanceToJunction)) * deltaTime   # Kinematic equation: v^2 = u^2 + 2as
            else:
                decelerationRate = currentSpeed * 0.1 #apply a small deceleration if the car is already very close to stopping
            # Apply the deceleration
            self.applyAcceleration(None, None, False, 0, decelerationRate, False, True, deltaTime, futurePosition, futureIndex)

        elif type == "slow":
            # Logic for slowing down when there's a junction ahead
            # Adjust target speed based on distance to junction and decelerate smoothly
            if distanceToJunction > 1:
                targetSpeed = min(5, currentSpeed - (distanceToJunction * 10))  # Slow down as junction approaches
    
                acceleration = (targetSpeed - currentSpeed) * 0.03
                # Apply the calculated deceleration or adjusted target speed
                self.applyAcceleration(distanceToJunction, 120, False, targetSpeed, acceleration, False, False, deltaTime, futurePosition, futureIndex)
        elif type == "car":
    # Calculate the target speed as slightly less than the car ahead's speed
            targetSpeed = car.speed - 5
            if targetSpeed < 0:
                targetSpeed = 0
            if self.speed > targetSpeed: #if the current speed is greater than the target speed then reduce it by 5
                if self.speed - 5 < 0:
                    self.speed = 0
                else:
                    self.speed -= 5
            elif self.speed < targetSpeed: #if the current speed is less than the target speed then increase it by 5
                if self.speed + 5 > targetSpeed:
                    self.speed = targetSpeed
                else:
                    self.speed += 5
            elif self.speed <= 0:
                self.speed = 0

    def applyAcceleration(self, lookaheadDistance, maxSpeed, isTurn, targetSpeed, acceleration, collision, junctionStop, deltaTime, futurePosition, futureIndex):
       # Apply pre-calculated deceleration or acceleration from calculateAcceleration()

        if junctionStop:
            self.speed += acceleration  # `acceleration` will be negative for deceleration
            # Ensure the car stops exactly 1 cell away
            remainingDistance = futureIndex - self.positionIndex
            if remainingDistance == 1:
                self.speed = 0  # Stop the car exactly 1 cell away from the junction
            elif self.speed <= 0:
                self.speed = 0  # Car has fully stopped

            return  # Early return since we are stopping or stopped

        elif isTurn:
            # Smooth deceleration for turns
            decelerationRate = max(10, (self.speed - targetSpeed) ) * deltaTime
            
            # Adjust speed based on deceleration
            if self.speed > targetSpeed:
                self.speed -= decelerationRate
            if self.speed <= targetSpeed:
                self.speed = targetSpeed  # Ensure the car doesn't go below the target speed for turns
            if self.speed < 20:
                self.speed = 20 #prevent the car from going too slow for turns

        elif collision:
            #if there is a car ahead then adjust speed accordingly
            if self.speed > targetSpeed:
                self.speed -= acceleration
            if self.speed <= targetSpeed:
                self.speed = targetSpeed  # Ensure the car doesn't go below the target speed for turns
        elif acceleration is not None and acceleration < 0:
            # Explicit deceleration for junctions
            self.speed += acceleration  # Acceleration should be negative for deceleration
            if self.speed < targetSpeed:
                self.speed = targetSpeed  # Ensure car slows down to the desired target speed
            if self.speed < 0:
                self.speed = 0  # Ensure speed does not go below 0  
        else:
            # Handle acceleration on straight roads or when no turn/junction
            remainingCells = len(self.path) - self.positionIndex  # Cells left until the end

            
            # Directly use the `targetSpeed` provided as a parameter
            # Ensure that the `targetSpeed` does not exceed `maxSpeed`
            if targetSpeed > maxSpeed:
                targetSpeed = maxSpeed
            
            # Dynamic acceleration with friction
            speedDifference = targetSpeed - self.speed  # How far we are from target speed
            distanceFactor = remainingCells / lookaheadDistance  # Adjust acceleration based on road length

            # Use easing for smooth acceleration
            accelerationRate = speedDifference * 0.003 * distanceFactor
            
            # Apply acceleration
            if self.speed < targetSpeed:
                self.speed += accelerationRate
            if self.speed > targetSpeed:
                self.speed = targetSpeed
            if self.speed < 20:
                self.speed = 20
        
        if self.speed < 0:
            self.speed = 0

    def isLightGreen(self, lights, futurePosition, futureIndex): #checks the colour of the traffic light
        #loop through the list to find the light that is in the futre position
        for i in range(len(lights)):
            light = lights[i]
            if light.cellID == futurePosition:
                break #found the matching light for the future position
        
        try:
        # Get the position before the junction
            prevIndex = futureIndex - 1
            if prevIndex < 0:
                return None  # No previous position

            prevPosition = self.path[prevIndex] #adjusts previous position based off of whether or not the cell being checked is on an odd or even grid cell
            if prevPosition[0] % 2 != 0  or prevPosition[1] % 2 != 0:
                prevPosition = (math.floor(prevPosition[0] /2), math.floor(prevPosition[1] /2)) #if the position is on an odd grid cell, adjust it ot match the logic grid
            else:
                prevPosition = (math.ceil(prevPosition[0] /2), math.ceil(prevPosition[1] /2)) #if the position is on an even grid cell, adjust it in the opposite direction
            #check the relative psotion of the future and previous positions to determine direction of travel
            if futurePosition[1] == prevPosition[1]-1:
                return light.leftRightState
            elif futurePosition[1] == prevPosition[1]+1:
                return light.leftRightState
            elif futurePosition[0] == prevPosition[0]-1:
                return light.upDownState
            elif futurePosition[0] == prevPosition[0]+1:
                return light.upDownState
                
            
        except IndexError:
            #handles out of bounds error
            print(f"Index error with futureIndex: {futureIndex}")
            return None

    def getCarColor(self, speed, maxSpeed):
        # Clamp speed between 0 and maxSpeed
        speed = max(0, min(speed, maxSpeed))
        # Calculate color components
        if speed < maxSpeed / 2: #if the car speed is less than half the max speed, then use red -> yellow gradient
            # From red to yellow (more vibrant)
            redValue = 255
            greenValue = int((speed / (maxSpeed / 2)) * 255)
        else: #otherwise use green -> yellow gradient
            # From yellow to green
            redValue = int((1 - (speed - maxSpeed / 2) / (maxSpeed / 2)) * 255)
            greenValue = 255
    
        
        return (redValue, greenValue, 0) #returns the RBG value for the car
    
    def draw(self, window):
        self.color = self.getCarColor(self.speed, 120) #gets the RBG value to use for the car
        rotatedSurface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        rotatedSurface.fill((0, 0, 0, 0))  # Fill with transparent background
        pygame.draw.rect(rotatedSurface, self.color , (0, 0, self.width, self.height))  # Draw the car on the rotated surface
        rotatedSurface = pygame.transform.rotate(rotatedSurface, self.angle)  # Create a rotated surface
        window.blit(rotatedSurface, self.rect) #Draw to the screen
          
class Toolbar(tk.Frame):
    def __init__(self, simulation, window, width, height, bg):
        super().__init__(window, width=width, height=height) #initialises parent class
        self.configure(bg=bg)
        self.pack_propagate(0) #disable automatic resizing
        label = tk.Label(self, text="Toolbar", bg="green", fg='white')
        label.pack(side="top", fill="x")
        self.simulation = simulation
        self.createSliders()
    def createSliders(self):
        sLabel = tk.Label(self, text = 'Speed Limit')
        sLabel.pack(pady=10)
        SpeedLimit = tk.Scale(self, orient='horizontal', from_=60, to=120, command=lambda val: self.simulation.updateValue('SpeedLimit', int(val)))
        SpeedLimit.pack()
        iLabel = tk.Label(self, text = 'Inflow')
        iLabel.pack(pady=10)
        Inflow = tk.Scale(self, orient= 'horizontal', from_=5, to =20, command= lambda val: self.simulation.alterInflow(float(val)/10))
        Inflow.pack()

        
    def getSliderValue(self, sliderName):
        slider = getattr(self, sliderName.lower(), None)  # Get the slider by name
        if slider is not None:
            return slider.get()  # Return the value of the slider
        else:
            raise AttributeError(f"No slider named '{sliderName}' found.")

class Graph:
    def __init__(self):
        global GadjacencyList, GroadCells, GlockedCells, GlAdjacencyList, Glanes  # Accessing global variables
        #initialising instance variables with corresponding global variables
        self.adjacencyList = {}
        self.roadCells = {}
        self.lockedCells = []
        self.LogicAdjacencyList = {}
        self.lanes = {}
    
    def safeGet(self, variable, default):
        try:
            return variable if variable else default
        except NameError:
            return default

    def addNode(self, node):
        if node not in self.adjacencyList:
            self.adjacencyList[node] = [] #adds the cell as a node in the adjacency list

    def addEdge(self, type, start, end, lane ):
        #function adds an edge to either a logic or visual adjacency list
        if type == "visual":
            #if the start node is not in the adjacency list then add it as a node first
            if start not in self.adjacencyList:
                self.adjacencyList[start] = []
            #if the end node is not in the adjacency list then add it as a node first
            if end not in self.adjacencyList:
                self.adjacencyList[end] = []
            # Add the edge
            self.adjacencyList[start].append(end)
            
        elif type == "logic":
            if start not in self.LogicAdjacencyList:
                self.LogicAdjacencyList[start] = []
            if end not in self.LogicAdjacencyList:
                self.LogicAdjacencyList[end] = []
            # Add the edge
            self.LogicAdjacencyList[start].append(end)
            #if a lane is not provided
            if lane != None:
                if lane not in self.lanes:
                    #if the lane does not yet exist in the dictionary, initialise an empty list for it
                    self.lanes[lane] = []
                    self.lanes[lane].append((start, end)) #add the edge to the corresponding list
                else:
                    self.lanes[lane].append((start, end))
    
    def removeEdge(self, type, cell):
        if type == "logic":
            if cell in self.LogicAdjacencyList: #iterate through each key in the logic adjacency list
                keysToUpdate = list(self.LogicAdjacencyList.keys()) #create a list of current key from the list for iteration
                for key in keysToUpdate: #iterate throigh each key
                    if cell in self.LogicAdjacencyList[key]: #if the cell is in any list, remove it
                        self.LogicAdjacencyList[key].remove(cell)
                del self.LogicAdjacencyList[cell]
            if cell in self.lanes: #delete any entries for this cell from the lanes dictionary
                del self.lanes[(cell, [])]
                
    def removeNode(self, type, node):
        if node in self.adjacencyList: #if the provided node is in the list
            del self.adjacencyList[node] #delete the node from the list
            for neighbours in self.adjacencyList.values(): #for the number of values in the dictionary
                if node in neighbours: #if the node is a neighbour
                    neighbours.remove(node) #remove it as a neighbour as well

    def getNeighbours(self, node): #returns all the values associated with the key 'node'
        return self.adjacencyList.get(node, []) 
    
    def lockCells(self): #adds every node that isnt in the list to the list
        for node in self.adjacencyList:
            if node not in self.lockedCells:
                self.lockedCells.append(node)

    def findRoadEnds(self): #finds a list of connected start and end node pairs
        # Create the directed graph from adjacency list
        nxGraph = self.createGraphFromEdges() #creates a graph from the adjacency list to then be traversed
        
        # Find nodes with no outgoing edges (end nodes)
        endNodes = [node for node in nxGraph.nodes() if nxGraph.out_degree(node) == 0] #finds nodes with no outer connections (dead-ends)
        # Find nodes with no incoming edges (start nodes)
        startNodes = [node for node in nxGraph.nodes() if nxGraph.in_degree(node) == 0] #finds nodes with no inner connections (start points)
        
        connectedEndNodePairs = [] #initialise empty list
        for start in startNodes: #iterate through every start node
            for end in endNodes: #iterates through every end node for every start node
                
                if start != end and nx.has_path(nxGraph, start, end): #if the start and end node arent the same and there is a path between the 2 points
                    if (end != (start[0]-1, start[1])) and (end != (start[0]+1, start[1])) and (end != (start[0], start[1]-1)) and (end != (start[0], start[1]+1)): #if the start and end point arent actually in the same cell
                        connectedEndNodePairs.append((start, end)) #adds the start and end node as a tuple to the list
        return connectedEndNodePairs #returns all the pairs
        
    def createGraphFromEdges(self):
        nxGraph = nx.DiGraph() #creates a graph using the networkx library
        for node, neighbours in self.LogicAdjacencyList.items(): #iterates through every node and neighbour in the logic adjacency list
            nxGraph.add_node(node) #add all nodes to the graph
            for neighbour in neighbours: #iterates through every neighbour
                nxGraph.add_edge(node, neighbour) #creates an edge between every node and its corresponding neighbour
        return nxGraph

class Button:

        def __init__(self,simulation, graph, image,size,pos,msg):
            self.simulation = simulation #composition
            self.name = msg #label of the button
            self.image = image #image of the button
            self.imageLarger = pygame.transform.scale(image, (size[0] + 10, size[1] + 10)) #larger version of button image
            self.rect = self.image.get_rect(topleft = pos) #rectangle defining the position and size of the button
            self.size = size #size of the button
            self.enlarged = False #flag to track if the button is enlarged
            self.isClicked = False #flag to track if a button is clicked
            self.msg = self.addText(msg) #text message on the button
            self.msgRect = self.msg.get_rect(center = self.rect.center) #rectangle for text position
            self.graph = graph

        def addText(self, msg): #function to add text to the button
            font = pygame.font.SysFont("Stencil", 18) #defining font style and size
            message = font.render(msg, 1, (255,255,255)) #renders text message
            return message
        
        def buttonFocus(self, screen, backgroundColour): 
            if self.rect.collidepoint(pygame.mouse.get_pos()): #check if mouse pointer is over the button
                if not self.enlarged: #enlarges the button and updates the position of the text
                    self.enlarged = True
                    self.rect = self.imageLarger.get_rect(center = self.rect.center)
                    self.msgRect = self.msg.get_rect(center=self.rect.center)
                screen.blit(self.imageLarger, self.rect.topleft) #draw the englarged button
            else:
                if self.enlarged: #shrink the button from its enlarged state and update text position
                    self.enlarged = False
                    pygame.draw.rect(screen, backgroundColour, self.rect) #Draw the background colour over the button area
                    self.rect = self.image.get_rect(topleft=(self.rect.x + 5, self.rect.y + 5)) #restore original button size
                    self.msgRect = self.msg.get_rect(center=self.rect.center) #update text position
                screen.blit(self.image, self.rect) #draw normal button
                
        def draw(self, screen, backgroundColour): #draws button on the screen
            self.buttonFocus(screen, backgroundColour) #check button focus and draw it accordingly
            screen.blit(self.msg, self.msgRect) #draw the text on the button
                       
        def buttonEvent(self,event):
            if event.type == pygame.MOUSEBUTTONDOWN: #check if mouse button is pressed
                if self.rect.collidepoint(event.pos): #check if mouse is clicked within button area
                    if self.name == "Place Road":
                        self.simulation.placeRoadMode = not self.simulation.placeRoadMode #toggle place road mode in simulation
                        if self.simulation.placeRoadMode: #checks if the mode is active
                            self.simulation.deleteRoadMode = False #disables the other 2 modes
                            self.simulation.simulationActive = False
                            self.simulation.juncMode = False
                    elif self.name == "Delete Road":
                        self.simulation.deleteRoadMode = not self.simulation.deleteRoadMode #toggle delete road mode in simulation
                        if self.simulation.deleteRoadMode: #checks if mode is active
                            self.simulation.placeRoadMode = False #disables the other 2 modes
                            self.simulation.simulationActive = False
                            self.simulation.juncMode = False
                    elif self.name == "Run":
                        self.simulation.simulationActive = not self.simulation.simulationActive #toggle simulation active state
                        if self.simulation.simulationActive: 
                            self.simulation.placeRoadMode = False #if the simulation is active disable the other 2 modes
                            self.simulation.deleteRoadMode = False
                            self.simulation.juncMode = False
                    elif self.name == "Junc":
                        self.simulation.juncMode = not self.simulation.juncMode
                        if self.simulation.juncMode:
                            self.simulation.placeRoadMode = False
                            self.simulation.deleteRoadMode = False
                            self.simulation.simulationActive = False
                    elif self.name == "Save":
                        # Perform the save operation
                        self.saveData()  # Call the save function from the button class
                    elif self.name == "Exit":
                        self.simulation.root.destroy()
                        exit()

        def loadUserID(self):
            # Check if userID is passed as an argument
            if len(sys.argv) > 1:
                userID = int(sys.argv[1])  # Get the userID from command line
            else:
                print("No userID provided.")
            return userID

        def convertDictKeys(self,d):
            #Convert tuple keys in a dictionary to string keys
            if isinstance(d, dict): #checks if the input is a dictionary
                return {str(k): self.convertDictKeys(v) for k, v in d.items()} #recursively process each key value pair in the dictionary
            elif isinstance(d, list): #if the input is a list
                return [self.convertDictKeys(item) for item in d] #recursively process each item in the list
            else:
                return d #if its not either then return the input back
    
        def saveData(self):
            userID = self.loadUserID()
            
            # Prepare data for saving
            dataToSave = {
                "adjacencyList": self.convertDictKeys(self.graph.adjacencyList),
                "roadCells": self.convertDictKeys(self.graph.roadCells),
                "lockedCells": self.convertDictKeys(self.graph.lockedCells),
                "lAdjacencyList": self.convertDictKeys(self.graph.LogicAdjacencyList),
                "lanes": self.convertDictKeys(self.graph.lanes),
            }

            conn = sqlite3.connect("user_simulations.db")
            cursor = conn.cursor()

            # Query to get all simulation IDs for the given userID
            cursor.execute("SELECT MAX(simulationID) FROM Simulations WHERE userID = ?", (userID,))
            result = cursor.fetchone()

            # Check if there was a result and increment it, or start from 1 if none found
            maxSimulationID = result[0] if result[0] is not None else 0
            nextSimulationID = maxSimulationID + 1

            conn.close()
            
            conn = sqlite3.connect("user_simulations.db")
            with conn:
                cursor = conn.cursor()
                # Insert into database and get the auto-incremented simulationID
                cursor.execute("INSERT INTO Simulations (userID, simulationID) VALUES (?, ?)", (userID, nextSimulationID))
                conn.commit()
                simulationID = cursor.lastrowid  # Retrieve the ID of the newly inserted row
            
            conn.close()
            
            # Define the directory and filename based on userID and simulationID
            saveDir = "simulations"
            filename = f"{userID}_{simulationID}.json"
            savePath = os.path.join(saveDir, filename)

            # Save data to the JSON file
            with open(savePath, "w") as f:
                json.dump(dataToSave, f, indent=4)
            
            print(f"Simulation data saved to {savePath} with simulationID {simulationID}.")
            
simulation = SimulationEditor()
simulation.setCarPath([(1, 1), (1, 2), (1, 3), (2, 3), (3, 3)])
simulation.root.mainloop()

