import pygame as pg
import math
import random
import copy

pg.font.init()
font = pg.font.SysFont("Courier", 8)

def printScr(text: str, posx: float, posy: float, colour: pg.Color, font: pg.font.Font, screen: pg.Surface):
    """
    Render text at (posx,posy) of screen, using font in provided colour.
    """
    render = font.render(text, True, colour)
    rect = render.get_rect()
    rect.center = posx, posy
    rect.left = posx
    screen.blit(render, rect)

class Vector2:
    def __init__(self, x, y):
        self.x = x
        self.y = y
    def __add__(self, other):
        x = self.x + other.x
        y = self.y + other.y
        return Vector2(x,y)
    def __sub__(self, other):
        x = self.x - other.x
        y = self.y - other.y
        return Vector2(x,y)
    def __mul__(self, other):
        x = self.x * other
        y = self.y * other
        return Vector2(x,y)
    def __rmul__(self, other):
        x = self.x * other
        y = self.y * other
        return Vector2(x,y)
    def dot(self, other):
        return self.x*other.x + self.y*other.y
    def magnitude(self):
        return math.sqrt(self.x**2 + self.y**2)
    def angle(self):
        return math.atan2(self.y, self.x)

class WindPetal:
    def __init__(self, pos, radius):
        self.pos = pos
        self.radius = radius
    def draw(self, screen, colour):
        pg.draw.circle(screen, colour, (self.pos.x,self.pos.y), self.radius)
    def Move(self, wind):
        self.pos += Vector2(wind,1+abs(wind))


class Entity:
    def __init__(self, pos, vel, accel, mass, maxConnections, movable, k, damping, maxSize):
        self.pos = pos
        self.vel = vel
        self.accel = accel
        self.mass = mass
        self.maxConnections = maxConnections
        self.movable = movable
        self.forces = Vector2(0,0)
        self.isSpring = False
        self.isBalloon = False
        self.k = k
        self.damping = damping
        self.maxSize = maxSize
        self.colour = (0,0,0)
    def draw(self, screen):
        pg.draw.circle(screen, self.colour, (self.pos.x, self.pos.y), 8)
        if not self.movable:
            pg.draw.circle(screen, (255,0,0), (self.pos.x, self.pos.y), 4)

    def Move(self, wind):
        if self.movable:
            self.accel = self.forces
            if self.pos.y >= 480:
                self.vel += self.accel
            else:
                self.vel += self.accel + Vector2(0,0.05*self.mass)
            if self.pos.y >= 480:
                self.pos += self.vel
            else:
                self.pos += self.vel + Vector2(wind/abs(self.mass),0)
        if self.pos.y > 480:
            self.pos.y = 480
            self.accel = Vector2(0,0)
            self.vel = Vector2(0,0)
        self.forces = Vector2(0,0)
    def testRemove(self, pos):
        return False

class Normal(Entity):
    def __init__(self, pos, vel, accel):
        self.pos = pos
        self.vel = vel
        self.accel = accel
        self.mass = 1
        self.movable = True
        self.maxConnections = 3
        self.k = 0.1
        self.damping = 0.01
        self.maxSize = 50
        self.forces = Vector2(0,0)
        self.isSpring = False
        self.isBalloon = False
        self.colour = (50,50,50)

class Balloon(Entity):
    def __init__(self, pos, vel, accel):
        self.pos = pos
        self.vel = vel
        self.accel = accel
        self.mass = -2
        self.movable = True
        self.maxConnections = 1
        self.k = 0.01
        self.damping = 1
        self.maxSize = 75
        self.forces = Vector2(0,0)
        self.isSpring = False
        self.isBalloon = True
        self.colour = (255,0,0)

class Heavy(Entity):
    def __init__(self, pos, vel, accel):
        self.pos = pos
        self.vel = vel
        self.accel = accel
        self.mass = 4
        self.movable = True
        self.maxConnections = 6
        self.k = 0.3
        self.damping = 0.001
        self.maxSize = 50
        self.forces = Vector2(0,0)
        self.isSpring = False
        self.isBalloon = False
        self.colour = (0,0,0)

class Spring:
    def __init__(self, attachment1, attachment2, equilibrium, k, damping):
        self.attachment1 = attachment1
        self.attachment2 = attachment2
        self.equilibrium = equilibrium
        self.k = k
        self.damping = damping
        self.isSpring = True
    def draw(self, screen):
        pg.draw.line(screen, (50,50,50), (self.attachment1.pos.x,self.attachment1.pos.y), (self.attachment2.pos.x,self.attachment2.pos.y), int(self.k*20)+1)
    def Move(self, wind):
        angle = (self.attachment1.pos - self.attachment2.pos).angle()
        magnitude = (self.attachment1.pos - self.attachment2.pos).magnitude() - self.equilibrium

        self.attachment1.forces += Vector2(-self.k*magnitude*math.cos(angle),-self.k*magnitude*math.sin(angle))
        self.attachment2.forces += Vector2(self.k*magnitude*math.cos(angle),self.k*magnitude*math.sin(angle))

        self.attachment1.forces -= self.attachment1.vel * damping
        self.attachment2.forces -= self.attachment2.vel * damping
    def testRemove(self, pos):
        """
        Return true if mouse intersects spring
        """

        ab = self.attachment2.pos - self.attachment1.pos
        ap = pos - self.attachment1.pos

        proj = ap.dot(ab)
        abLenSquared = ab.magnitude()**2
        d = (proj/abLenSquared if abLenSquared != 0 else 1)

        if d <= 0:
            cp = self.attachment1.pos
        elif d >= 1:
            cp = self.attachment2.pos
        else:
            cp = self.attachment1.pos + ab * d

        distance = (pos - cp).magnitude()
        

        
        return distance < 2

def SpringSquare(size, k, damping):
    objects = [
        Entity(Vector2(50+20*(x%size),50+20*(x//size)), Vector2(0,0), Vector2(0,0), True)
        for x in range(size**2)
    ]
    springs = []
    springValues = []
    for i in range(len(objects)):
        for j in range(len(objects)):
            if (i,j) not in springValues:
                if (objects[i].pos - objects[j].pos).magnitude() < 40:
                    springs.append(Spring(objects[i], objects[j], (objects[i].pos - objects[j].pos).magnitude(), k, damping))
                springValues.append((i,j))
    objects += springs
    return objects
def SpringBridge(size, thickness, k, damping):
    objects = []
    entities = []
    springs = []
    for j in range(thickness):
        print(j)
        for i in range(size):
            entities.append(Entity(Vector2(40+20*i,20+20*j),Vector2(0,0),Vector2(0,0),True))   
        for i in range(size-1):
            springs.append(Spring(entities[i+j*size],entities[i+1+j*size],20,k,damping))
        if j > 0:
            for i in range(size):
                springs.append(Spring(entities[i+(j-1)*size],entities[i+j*size],20,k,damping))
            for i in range(1, size):
                springs.append(Spring(entities[i+(j-1)*size],entities[i+j*size-1],20,k,damping))
    entities[0].movable = False
    entities[size-1].movable = False
    objects = entities + springs
    
screen = pg.display.set_mode((640,480))
clock = pg.time.Clock()

size = 0
thickness = 10
k = 0.1
damping = 0.01

objects = [
    Entity(Vector2(138 + i*40,480),Vector2(0,0),Vector2(0,0), 5, 0, False, 0, 0, 0)
    for i in range(-5, 25)
]
entities = []
springs = []

tempSelections = [Normal(Vector2(0,0), Vector2(0,0), Vector2(0,0)),Balloon(Vector2(0,0), Vector2(0,0), Vector2(0,0)), Heavy(Vector2(0,0),Vector2(0,0),Vector2(0,0))]
selectionWheel = [Normal, Balloon, Heavy]

initialPartCounts =     [-1,     5,    3]
partCounts = copy.copy(initialPartCounts)

selected = 1

timer = 0

holdingMB = True
shift = False
stableTimer = 0.0
height = 0.0
oldHeight = 0.0
maxHeight = 0.0
windStrength = 3
oldWind = 0
newWind = 0
wind = 0.0
windTimer = 300
windLerpTime = 0
windLerpTimer = 0

dayTimer = 0
dayOldColour = (135,206,235)
dayCurrColour = [135,206,235]
dayNewColour = (135,206,235)
dayIndex = 0

petalOldColour = (255,183,197)
petalCurrColour = [255,183,197]
petalNewColour = (255,183,197)

grassOldColour = (0,154,23)
grassCurrColour = [0,154,23]
grassNewColour = (0,154,23)

daylightCycle = [
                 (550,(135,206,235)), 
                 (750, (135,206,235)), 
                 (900, (0,0,102)),
                 (1500, (0,0,102)),
                 (2000, (0,0,102)),
                 (2100, (135,206,235))
]
petalCycle = [
                (550,(255,183,197)), 
                 (750, (255,183,197)), 
                 (900, (128,92,150)),
                 (1500, (128,92,150)),
                 (2000, (128,92,150)),
                 (2100, (255,183,197))
]
grassCycle = [
                (550,(0,154,23)), 
                 (750, (0,154,23)), 
                 (900, (0,77,63)),
                 (1500, (0,77,63)),
                 (2000, (0,77,63)),
                 (2100, (0,154,23))
]

petals = []
while 1:
    for event in pg.event.get():
        if event.type == pg.KEYDOWN:
            if event.key == pg.K_RIGHT:
                selected = (selected + 1) % len(selectionWheel)
            elif event.key == pg.K_LEFT:
                selected = (selected - 1) % len(selectionWheel)


    
    
    shift = False
    windLerpTimer -= 1

    dayTimer += 1
    if dayTimer > daylightCycle[dayIndex][0]:
        dayIndex += 1
        if dayIndex >= len(daylightCycle):
            dayIndex = 0
            dayTimer = 0
        dayOldColour = dayCurrColour
        dayNewColour = daylightCycle[dayIndex][1]
        petalOldColour = petalCurrColour
        petalNewColour = petalCycle[dayIndex][1]
        grassOldColour = grassCurrColour
        grassNewColour = grassCycle[dayIndex][1]

    dayCurrColour[0] += (dayNewColour[0]-dayOldColour[0])/(daylightCycle[dayIndex][0]-daylightCycle[(dayIndex-1) % len(daylightCycle)][0])
    dayCurrColour[1] += (dayNewColour[1]-dayOldColour[1])/(daylightCycle[dayIndex][0]-daylightCycle[(dayIndex-1) % len(daylightCycle)][0])
    dayCurrColour[2] += (dayNewColour[2]-dayOldColour[2])/(daylightCycle[dayIndex][0]-daylightCycle[(dayIndex-1) % len(daylightCycle)][0])

    petalCurrColour[0] += (petalNewColour[0]-petalOldColour[0])/(petalCycle[dayIndex][0]-petalCycle[(dayIndex-1) % len(petalCycle)][0])
    petalCurrColour[1] += (petalNewColour[1]-petalOldColour[1])/(petalCycle[dayIndex][0]-petalCycle[(dayIndex-1) % len(petalCycle)][0])
    petalCurrColour[2] += (petalNewColour[2]-petalOldColour[2])/(petalCycle[dayIndex][0]-petalCycle[(dayIndex-1) % len(petalCycle)][0])

    grassCurrColour[0] += (grassNewColour[0]-grassOldColour[0])/(grassCycle[dayIndex][0]-grassCycle[(dayIndex-1) % len(grassCycle)][0])
    grassCurrColour[1] += (grassNewColour[1]-grassOldColour[1])/(grassCycle[dayIndex][0]-grassCycle[(dayIndex-1) % len(grassCycle)][0])
    grassCurrColour[2] += (grassNewColour[2]-grassOldColour[2])/(grassCycle[dayIndex][0]-grassCycle[(dayIndex-1) % len(grassCycle)][0])

    
    screen.fill(dayCurrColour)
    pg.draw.rect(screen, grassCurrColour, pg.Rect(0,428,640,80))
    if random.random() > 0.8:
        petals.append(WindPetal(Vector2(random.randint(-100,740),0),random.randint(1,8)/2))

    for i, petal in enumerate(petals):
        petal.draw(screen, petalCurrColour)
        petal.Move(wind)
        if petal.pos.y > 480:
            petals.pop(i)
    pg.draw.line(screen, (100,100,100), (0,480-maxHeight), (640,480-maxHeight),2)
    printScr("Click to destroy connections,",8,8,(0,0,0),font,screen)
    printScr("Shift-click to add a point",8,20,(0,0,0),font,screen)

    if windLerpTimer < 1:
        windTimer -= 1
        if windTimer < 1:
            oldWind = wind
            newWind = ((random.random()-0.5)*windStrength if random.random() < 0.8 else 0.0) 
            windLerpTime = 90 + random.randint(-20, 20)
            windLerpTimer = 90 + random.randint(-20, 20)
            windTimer = 300 + random.randint(-100,100)
    else:
        wind += (newWind-oldWind)/windLerpTime
    printScr(f"Wind:{wind:2.3}",8,68,(0,0,0),font,screen)
    shift = pg.key.get_pressed()[pg.K_LSHIFT]
    if pg.key.get_pressed()[pg.K_r]:
        objects = [
            Entity(Vector2(138 + i*40,480),Vector2(0,0),Vector2(0,0),0, 0, False, 0, 0, 0)
            for i in range(-5, 25)
        ]
        partCounts = copy.copy(initialPartCounts)
    mousex, mousey = pg.mouse.get_pos()
    for i, object in enumerate(objects):
        object.Move(wind)
        if pg.mouse.get_pressed()[0] and not(shift):
            if object.testRemove(Vector2(mousex, mousey)):
                objects.pop(i)      
        object.draw(screen)

    if shift:
        pg.draw.circle(screen, (100,100,100), (mousex, mousey), 8)
        temp = []
        for entity in objects:
            if not(entity.isSpring):
                if (Vector2(mousex, mousey) - entity.pos).magnitude() < tempSelections[selected].maxSize and not(entity.isBalloon):
                    temp.append(entity.pos)
        for i, entity in enumerate(sorted(temp, key=lambda l:(Vector2(mousex, mousey) - l).magnitude())):
            if i < tempSelections[selected].maxConnections:
                pg.draw.line(screen, (100,100,100), (mousex,mousey), (entity.x,entity.y), int(k*20)+1)
    if not(holdingMB) and shift and pg.mouse.get_pressed()[0] and partCounts[selected] != 0:
        partCounts[selected] -= 1
        holdingMB = True
        stableTimer = 0.0
        springs = []
        a = selectionWheel[selected](Vector2(mousex, mousey),Vector2(0,0),Vector2(0,0))
        temp = []
        for entity in objects:
            if not(entity.isSpring):
                if (a.pos - entity.pos).magnitude() < a.maxSize and not(entity.isBalloon):
                    temp.append(entity)
        for i, entity in enumerate(sorted(temp, key=lambda l:(Vector2(mousex, mousey) - l.pos).magnitude())):
            if i < a.maxConnections:
                objects.append(Spring(a, entity, (a.pos-entity.pos).magnitude(), a.k, a.damping))
        objects.append(a)
    height = 0.0
    for entity in objects:
        if not(entity.isSpring or entity.isBalloon):
            if (480-entity.pos.y) > height:
                height = 480.0-entity.pos.y
    if abs(oldHeight - height) < 1:
        stableTimer += 1
    else:
        stableTimer = 0.0
    if stableTimer >= 150:
        printScr("Stable",8,56,(0,100,0),font,screen)
        if height > maxHeight:
            maxHeight = height
    else:
        printScr(f"Not Stable ({math.floor(stableTimer/3)/10}/5 s)",8,56,(100,0,0),font,screen)
    printScr(f"Structure Height:{height:3.5}",8,32,(0,0,0),font,screen)
    printScr(f"Max Stable Height:{maxHeight:3.5}",8,44,(0,0,0),font,screen)
    printScr("R to reset",8,80,(0,0,0),font,screen)

    pg.draw.circle(screen, tempSelections[selected].colour, (630, 10), 8)
    printScr((f"{partCounts[selected]}" if partCounts[selected] >= 0 else "INF"), 600, 10, (0,0,0), font, screen)
    
    if not(pg.mouse.get_pressed()[0]):
        holdingMB = False

    oldHeight = height
    pg.event.pump()
    pg.display.flip()
    clock.tick(30)
    if timer % 30 == 1:
        print(clock.get_fps())
    timer += 1