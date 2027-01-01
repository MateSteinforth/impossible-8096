"""The head in the status bar, set by hand: 5 characters wide, five rows that show the upper half of their characters and a whole one"""
FACES=dict(
 ahead="e9 66 66 66 df/66 66 66 66 66/66 be a2 bc 66/f4 bd a0 bd ea/a0 ce 81 cd 66/5f ad c3 ad 69",
 left ="e9 66 66 66 df/66 66 66 66 66/66 be a2 bc 66/f4 9b a0 9b ea/a0 ce 81 cd 66/5f ad c3 ad 69",
 right="e9 66 66 66 df/66 66 66 66 66/66 be a2 bc 66/f4 9d a0 9d ea/a0 ce 81 cd 66/5f ad c3 ad 69",
 hurt ="e9 66 66 66 df/66 66 66 66 66/66 be 66 bc 66/f4 bd 66 bd ea/a0 ce 81 cd 66/5f c3 c3 66 69",
 worse="e9 66 66 66 df/66 66 66 66 66/66 be 66 66 66/66 d1 66 bd ea/66 66 81 66 66/5f 66 c3 e8 69",
 dead ="20 20 20 20 20/e9 66 66 66 df/66 66 66 66 66/f4 d6 a0 d6 ea/66 ce 81 66 66/5f c3 c3 e8 69",
 fire ="e9 66 66 66 df/66 66 66 66 66/66 be a2 bc 66/f4 bd a0 bd ea/a0 ce 81 cd 66/5f fc f1 fe 69",
 ouch ="e9 66 66 66 df/66 66 66 66 66/66 ce a0 cd 66/f4 b8 a0 b8 ea/a0 ce 81 cd 66/5f a0 d1 a0 69")
def faces(): return [[int(x,16) for r in f.split('/') for x in r.split()] for f in FACES.values()]
