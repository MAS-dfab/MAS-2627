from perlin_noise import PerlinNoise

noise = PerlinNoise(octaves=1, seed=1000)
t1 = 0
t2 = 0
for i in range(10):
    t1, t2 = t1 + 0.01, t2 + 0.01
    print(noise([t1, t2]))