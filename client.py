import pygame
import socket
import pickle
import time
import sys
import math
from tkinter import *

pygame.init()

name_of_lobby = None
name = None
s = None
BUFF_SIZE = 8192
TIME_OUT = 5


def scan(host, port):
    global name_of_lobby, name, s

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        s.connect((host, port))
    except Exception as e:
        error_label.config(text=f'Server not found: {str(e)}')
        return
    
    try:
        temp_name_of_lobby = pickle.loads(s.recv(BUFF_SIZE))['lobby']
    except Exception as e:
        error_label.config(text=f'Error receiving data: {str(e)}')
        s.close()
        return

    temp_name = name_entry.get()
    if temp_name == '':
        error_label.config(text='Username is empty')
        s.close()
        return
    
    try:
        s.send(temp_name.encode('utf8'))
        recv_name = s.recv(BUFF_SIZE).decode('utf8')
    except Exception as e:
        error_label.config(text=f'Connection error: {str(e)}')
        s.close()
        return

    if recv_name == 'success':
        name = temp_name
        name_of_lobby = temp_name_of_lobby
        root.destroy()
        return
    
    error_label.config(text='Username already exists')
    s.close()


def click():
    try:
        host, port = host_entry.get().split(':')
    except:
        error_label.config(text='Error server name')
        return
    port = int(port)
    scan(host, port)


root = Tk()
root.title('GAME | Connect Form')
root.resizable(False, False)
host_label = Label(text='HOST: ', font='Arial 16 bold')
host_label.grid(row=0, column=0)
host_entry = Entry(font='Arial 16 bold')
host_entry.grid(row=0, column=1, padx=5, pady=5)
name_label = Label(text='NAME: ', font='Arial 16 bold')
name_label.grid(row=1, column=0)
name_entry = Entry(font='Arial 16 bold')
name_entry.grid(row=1, column=1, padx=5, pady=5)
button = Button(text='CONNECT', font='Arial 16 bold', width=25, bg='black', fg='white', command=lambda: click())
button.grid(row=2, columnspan=2, padx=5, pady=5)
error_label = Label(text='', font='Arial 8 bold', fg='red')
error_label.grid(row=3, columnspan=2, padx=5, pady=5)
root.mainloop()


class Bullet:
    def __init__(self, x, y, sin, cos, owner) -> None:
        self.x = x
        self.y = y
        self.w = 5
        self.h = 5
        self.dist = 5000
        self.speed = 10
        self.sin = sin
        self.cos = cos
        self.owner = owner

    def __repr__(self) -> str:
        return f'Bullet from {self.owner}'
    
    def move(self):
        self.dist -= ((self.x - self.x + self.speed*self.cos) ** 2 + (self.y - self.y + self.speed*self.sin) ** 2)**0.5
        self.x = self.x + self.speed*self.cos
        self.y = self.y + self.speed*self.sin
        self.speed -= (self.speed ** 2) / 1000
        if self.dist <= 0 or self.speed <= 0.5:
            if self in game.bullets:
                game.bullets.remove(self)
            del self

    def draw(self, sc):
        pygame.draw.rect(sc, (255, 255, 0), (self.x, self.y, self.w, self.h), border_radius=360)


class Player:
    def __init__(self, x, y, name, player_id, color=(255, 0, 0)) -> None:
        self.id = player_id
        self.sx = x
        self.sy = y
        self.x = x
        self.y = y
        self.w = 50
        self.h = 50
        self.hpw = round(4/5 * self.w)
        self.hph = 10
        self.speed = 2
        self.gl = 50
        self.angle = 0
        self.sin_a = 0
        self.cos_a = 1
        self.hp = 100
        self.name = name
        self.color = color
        self.can_shoot = True
        self.is_dead = False
        self.dead_time = None
        self.kills = 0
        self.deaths = 0
        self.denies = 0
    
    def __repr__(self) -> str:
        return f'Player {self.id}'

    def move_up(self):
        next_rect = pygame.Rect(self.x, self.y - self.speed, self.w, self.h)
        if self.y - self.speed >= 0 and all([not next_rect.colliderect(wall.get_rect()) for wall in game.walls]):
            self.y -= self.speed

    def move_left(self):
        next_rect = pygame.Rect(self.x - self.speed, self.y, self.w, self.h)
        if self.x - self.speed >= 0 and all([not next_rect.colliderect(wall.get_rect()) for wall in game.walls]):
            self.x -= self.speed

    def move_down(self):
        next_rect = pygame.Rect(self.x, self.y + self.speed, self.w, self.h)
        if self.y + self.speed <= HEIGHT - self.h and all([not next_rect.colliderect(wall.get_rect()) for wall in game.walls]):
            self.y += self.speed

    def move_right(self):
        next_rect = pygame.Rect(self.x + self.speed, self.y, self.w, self.h)
        if self.x + self.speed <= WIDTH - self.w and all([not next_rect.colliderect(wall.get_rect()) for wall in game.walls]):
            self.x += self.speed

    def respawn(self):
        self.hp = 100
        self.x = self.sx
        self.y = self.sy
        self.is_dead = False   

    def get_new_angle(self, mx, my):
        if self.is_dead:
            if time.time() - self.dead_time >= 5:
                self.respawn()
                 
        centerx, centery = self.x+self.w//2, self.y+self.h//2
        a, b = mx-centerx, my-centery
        c = (a**2 + b**2)**0.5
        if c == 0:
            c += 0.0000000001
        self.cos_a = a/c
        self.sin_a = abs(b/c)
        self.angle = 360 - math.degrees(math.acos(self.cos_a))
        if my < centery:
            self.sin_a = -self.sin_a
            self.angle = 360 - math.degrees(-math.acos(self.cos_a)) % 360

    def onclick(self):
        if not self.is_dead:
            centerx, centery = self.x+self.w//2, self.y+self.h//2
            x1 = centerx + self.gl*self.cos_a
            y1 = centery + self.gl*self.sin_a
            new_bullet_rect = pygame.Rect(x1, y1, 5, 5)
            if self.can_shoot and all([not new_bullet_rect.colliderect(wall.get_rect()) for wall in game.walls]):
                game.bullets.append(Bullet(x1, y1, self.sin_a, self.cos_a, self))
                self.can_shoot = False

    def draw(self, sc):
        if self.is_dead:
            if time.time() - self.dead_time >= 5:
                self.hp = 100
                self.x = self.sx
                self.y = self.sy
                self.is_dead = False    
        else:
            centerx, centery = self.x+self.w//2, self.y+self.h//2
            x1 = centerx + self.gl*self.cos_a
            y1 = centery + self.gl*self.sin_a

            pygame.draw.line(sc, self.color, (centerx, centery), (x1, y1), 4)
            pygame.draw.rect(sc, self.color, (self.x, self.y, self.w, self.h), border_radius=360)
            pygame.draw.rect(sc, (255, 255, 255), (self.x+self.w // 2 - self.hpw // 2, self.y+self.h // 2 - self.hph // 2, self.hpw, self.hph))
            pygame.draw.rect(sc, (0, 255, 0), (self.x+self.w // 2 - self.hpw // 2, self.y+self.h // 2 - self.hph // 2, self.hpw*self.hp // 100, self.hph))

    def collide(self, bullet: Bullet):
        bullet_rect = pygame.Rect(bullet.x, bullet.y, bullet.w, bullet.h)
        player_rect = pygame.Rect(self.x, self.y, self.w, self.h)
        if player_rect.colliderect(bullet_rect):
            self.hp -= bullet.speed
            if bullet in game.bullets:
                game.bullets.remove(bullet)
            if self.hp <= 0:
                self.deaths += 1
                if bullet.owner.color == self.color:
                    bullet.owner.denies += 1
                else:
                    bullet.owner.kills += 1
                self.is_dead = True
                self.dead_time = time.time()
            del bullet


class Wall:
    def __init__(self, x, y, w, h) -> None:
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.rectl = pygame.Rect(self.x, self.y, 5, self.h)
        self.rectt = pygame.Rect(self.x, self.y, self.w, 5)
        self.rectr = pygame.Rect(self.x+self.w-5, self.y, 5, self.h)
        self.rectb = pygame.Rect(self.x, self.y+self.h-5, self.w, 5)

    def __repr__(self) -> str:
        return f'Wall {self.x} {self.y} {self.w} {self.h}'

    def collide(self, bullet: Bullet):
        bullet_rect = pygame.Rect(bullet.x, bullet.y, bullet.w, bullet.h)
        if self.rectl.colliderect(bullet_rect):
            bullet.cos = -bullet.cos
        if self.rectr.colliderect(bullet_rect):
            bullet.cos = -bullet.cos
        if self.rectt.colliderect(bullet_rect):
            bullet.sin = -bullet.sin
        if self.rectb.colliderect(bullet_rect):
            bullet.sin = -bullet.sin

    def draw(self, sc):
        pygame.draw.rect(sc, (96, 96, 96), (self.x, self.y, self.w, self.h))
    
    def get_rect(self):
        return pygame.Rect(self.x, self.y, self.w, self.h)
    

class Game:
    def __init__(self) -> None:
        self.players: list[Player] = []
        self.bullets: list[Bullet] = []
        self.walls: list[Wall] = []
        self.lastkills = []

    def get_player_by_id(self, player_id):
        for i in self.players:
            if i.id == player_id:
                return i
    

ping_start = time.time()
try:
    s.send(' '.encode('utf8'))
except:
    sys.exit()

data = pickle.loads(s.recv(BUFF_SIZE))
ping_end = time.time()
ping = round((ping_end - ping_start) * 1000, 2)
WIDTH, HEIGHT = data['width'], data['height']
FPS = data['fps']

game: Game = data['game']
player = game.get_player_by_id(data['player_id'])
sc = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

pygame.display.set_caption(f'GAME | LOBBY: {name_of_lobby}')

running = True

font = pygame.font.SysFont('Arial', 100, bold=True)
font1 = pygame.font.SysFont('Arial', 20, bold=True)
font2 = pygame.font.SysFont('Arial', 40, bold=True)
font3 = pygame.font.SysFont('Arial', 15, bold=True)

while running:
    mx, my = pygame.mouse.get_pos()
    keyspress = {'w': False, 'a': False, 's': False, 'd': False, 'ms': False, 'mx': mx, 'my': my}
    for i in pygame.event.get():
        if i.type == pygame.QUIT:
            running = False
    sc.fill('black')
    keys = pygame.key.get_pressed()
    if keys[pygame.K_w]:
        keyspress['w'] = True
    if keys[pygame.K_a]:
        keyspress['a'] = True
    if keys[pygame.K_s]:
        keyspress['s'] = True
    if keys[pygame.K_d]:
        keyspress['d'] = True
    if pygame.mouse.get_pressed()[0]:
        keyspress['ms'] = True
    for pl in game.players:
        if pl != player:
            pl.draw(sc)
            if not pl.is_dead:
                pl_name = pl.name if len(pl.name) <= 10 else pl.name[:10] + '...'
                sx, sy = font3.size(pl_name)
                rndrnm = font3.render(pl_name, True, (255, 255, 255))
                sc.blit(rndrnm, (pl.x + pl.w // 2 - sx // 2, pl.y - 5 - sy))
    player.draw(sc)
    if not player.is_dead:
        sx, sy = font3.size(f"You")
        rndrnm = font3.render("You", True, (0, 255, 0))
        sc.blit(rndrnm, (player.x + player.w // 2 - sx // 2, player.y - 5 - sy))
    if player.is_dead:
        tm = 1+int(5 - (time.time() - player.dead_time))
        tw, th = font.size(str(tm))
        fr = font.render(str(tm), True, (255, 255, 255))
        sc.blit(fr, (WIDTH // 2 - tw // 2, HEIGHT // 2 - th // 2))
    for bullet in game.bullets:
        bullet.draw(sc)
    for wall in game.walls:
        wall.draw(sc)
    rndrname = font1.render(f"NAME: {name}", True, (255, 255, 255))
    sc.blit(rndrname, (10, 10))
    rndrscore = font1.render(f"K: {player.kills} / D: {player.deaths} / DN: {player.denies}", True, (255, 255, 255))
    sc.blit(rndrscore, (10, 40))
    rndrping = font1.render(f"PING: {ping} ms", True, (255, 255, 255))
    sc.blit(rndrping, (10, HEIGHT-30))
    rndrfps = font1.render(f"FPS: {round(clock.get_fps(), 2)}", True, (255, 255, 255))
    sc.blit(rndrfps, (10, HEIGHT-60))
    for j, i in enumerate(list(reversed(game.lastkills))):
        sx, sy = font1.size(f"{i[1]}")
        rndrkill = font1.render(f"{i[1]}", True, i[3])
        sc.blit(rndrkill, (WIDTH - 10 - sx, 10+30*j))
        sx1, sy1 = font1.size(f"{i[0]} --> ")
        rndrkill = font1.render(f"{i[0]} --> ", True, i[2])
        sc.blit(rndrkill, (WIDTH - 10 - sx - sx1, 10+30*j))
    if keys[pygame.K_TAB]:
        for j, i in enumerate(data["tab"]):
            rndrtab = font2.render(f"{j+1}. {i[0]} / {i[1]} / {i[2]} / {i[3]}", True, i[-1])
            sc.blit(rndrtab, (420, 100+40*j))
    data = {"keys": keyspress}
    ping_start = time.time()
    s.send(pickle.dumps(data))
    data = pickle.loads(s.recv(BUFF_SIZE))
    ping_end = time.time()
    ping = round((ping_end - ping_start) * 1000, 2)
    game: Game = data['game']
    player = game.get_player_by_id(data['player_id'])
    pygame.display.flip()
    clock.tick(FPS)
