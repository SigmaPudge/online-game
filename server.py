import socket
from threading import Thread
import json
import pickle
import time
import pygame
import os
import sys
import math

if sys.platform == 'win32':
    os.system('cls')
else:
    os.system('clear')

pygame.init()
BUFF_SIZE = 8192
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
server_data = json.load(open('server_config.json'))
host = server_data['HOST']
port = server_data["PORT"]
WIDTH, HEIGHT = server_data["WIDTH"], server_data["HEIGHT"]
FPS = server_data["MAX_FPS"]
s.bind((host, port))
s.listen(0)
name_of_lobby = input('NAME OF LOBBY: ')
if host == '0.0.0.0':
    print(f'SERVER STARTING ON ALL ADDRESS - 127.0.0.1:{port}')
else:
    print(f'SERVER STARTING ON {host}:{port}')
clients = []
usernames = []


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
                game.lastkills.append([bullet.owner.name, self.name, bullet.owner.color, self.color])
                game.lastkills = game.lastkills[-3:]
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
    

game = Game()
game.walls.append(Wall(100, 100, 40, 200))
game.walls.append(Wall(WIDTH-140, 100, 40, 200))
game.walls.append(Wall(100, 500, 40, 200))
game.walls.append(Wall(WIDTH-140, 500, 40, 200))
game.walls.append(Wall(300, 300, 40, 200))
game.walls.append(Wall(WIDTH-340, 300, 40, 200))
game.walls.append(Wall(WIDTH//2-200, 60, 400, 40))
game.walls.append(Wall(WIDTH//2-200, 700, 400, 40))


def start_new_client(conn, addr):
    global game
    print(f'NEW CONNECTION FROM {addr}')
    try:
        conn.send(pickle.dumps({'lobby': name_of_lobby}, protocol=pickle.HIGHEST_PROTOCOL))
        name = conn.recv(BUFF_SIZE).decode('utf8')
        while name in usernames:
            conn.send('exists'.encode('utf8'))
            name = conn.recv(BUFF_SIZE).decode('utf8')
        conn.send('success'.encode('utf8'))
        conn.recv(BUFF_SIZE)
    except Exception as e:
        print(f'CONNECTION FROM {addr} CLOSE: {e}')
        return
    usernames.append(name)
    new_player_id = max([0] + [i.id for i in game.players]) + 1
    if len(game.players) % 2 == 0:
        game.players.append(Player(10, 200, name, new_player_id, (0, 0, 255)))
    else:
        game.players.append(Player(WIDTH-60, 200, name, new_player_id, (255, 0, 0)))
    tab = [[plyr.name, plyr.kills, plyr.deaths, plyr.denies, plyr.color] for plyr in game.players]
    for i in range(len(tab)):  
        for j in range(0, len(tab) - i - 1):
            if tab[j][1] < tab[j + 1][1]:  
                tab[j], tab[j + 1] = tab[j + 1], tab[j] 
            if tab[j][1] == tab[j + 1][1]:
                if tab[j][2] > tab[j + 1][2]:  
                    tab[j], tab[j + 1] = tab[j + 1], tab[j] 
                if tab[j][2] == tab[j + 1][2]:
                    if tab[j][3] < tab[j + 1][3]:  
                        tab[j], tab[j + 1] = tab[j + 1], tab[j] 
    data = {"game": game, "player_id": new_player_id, "width": WIDTH, "height": HEIGHT, "fps": FPS, "tab": tab}
    conn.send(pickle.dumps(data, protocol=pickle.HIGHEST_PROTOCOL))
    while True:
        try:
            data = conn.recv(BUFF_SIZE)
            if not data:
                break
            keys = pickle.loads(data)["keys"]
            player = game.get_player_by_id(new_player_id)
            for bullet in game.bullets[:]: 
                for pl in game.players:
                    if not pl.is_dead:
                        pl.collide(bullet)
                bullet.move()
            for wall in game.walls:
                for bullet in game.bullets:
                    wall.collide(bullet)
            player.get_new_angle(keys['mx'], keys['my'])
            if keys['w']:
                player.move_up()
            if keys['a']:
                player.move_left()
            if keys['s']:
                player.move_down()
            if keys['d']:
                player.move_right()

            if keys['ms']:
                player.onclick()
            else:
                player.can_shoot = True
            tab = [[plyr.name, plyr.kills, plyr.deaths, plyr.denies, plyr.color] for plyr in game.players]
            for i in range(len(tab)):  
                for j in range(0, len(tab) - i - 1):
                    if tab[j][1] < tab[j + 1][1]:  
                        tab[j], tab[j + 1] = tab[j + 1], tab[j] 
                    if tab[j][1] == tab[j + 1][1]:
                        if tab[j][2] > tab[j + 1][2]:  
                            tab[j], tab[j + 1] = tab[j + 1], tab[j] 
                        if tab[j][2] == tab[j + 1][2]:
                            if tab[j][3] < tab[j + 1][3]:  
                                tab[j], tab[j + 1] = tab[j + 1], tab[j] 
            data = {"game": game, "player_id": new_player_id, "tab": tab}
            conn.send(pickle.dumps(data, protocol=pickle.HIGHEST_PROTOCOL))
        except (ConnectionResetError, BrokenPipeError) as e:
            print(f"Client {addr} disconnected: {e}")
            break
        except Exception as ex:
            print(f"Error with {addr}: {ex}")
            break
    player = game.get_player_by_id(new_player_id)
    if player:
        game.players.remove(player)
    if conn in clients:
        clients.remove(conn)
    if name in usernames:
        usernames.remove(name)
    conn.close()
    print(f'CONNECTION FROM {addr} CLOSED')


while True:
    conn, addr = s.accept()
    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    clients.append(conn)
    Thread(target=lambda: start_new_client(conn, addr)).start()

s.close()