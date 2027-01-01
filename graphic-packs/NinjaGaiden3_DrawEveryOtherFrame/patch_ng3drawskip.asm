[NG3_DrawEveryOtherFrame]
moduleMatches = 0x28349c7d

.origin = codecave

# 1 on the frames that are not drawn
_ng3Phase:
.int 0
_ng3SkipNow:
.int 0
_ng3PresentSkip:
.int 0
_ng3PresentNow:
.int 0

# frame function 03502c88: the first render pass (03619b70 -> 03a99b50); decides this frame
# skipped only at swap interval 1 (gameplay at 60), never at 2 (cutscenes at 30)
_ng3Pre:
lis r11, 0x1276
lwz r12, -0x3ebc(r11)
cmpwi r12, 1
lis r11, _ng3Phase@ha
li r12, 0
bne _ng3PreDecided
lwz r12, _ng3Phase@l(r11)
xori r12, r12, 1
_ng3PreDecided:
stw r12, _ng3Phase@l(r11)
lis r11, _ng3SkipNow@ha
stw r12, _ng3SkipNow@l(r11)
lis r11, _ng3PresentSkip@ha
stw r12, _ng3PresentSkip@l(r11)
cmpwi r12, 0
bne _ng3Return
lis r12, 0x03a9
ori r12, r12, 0x9b50
mtctr r12
bctr

# 03502c94: the scene (02510be0)
_ng3Scene:
lis r11, _ng3SkipNow@ha
lwz r12, _ng3SkipNow@l(r11)
cmpwi r12, 0
bne _ng3Return
lis r12, 0x0251
ori r12, r12, 0x0be0
mtctr r12
bctr

# 03502e48: the last render pass (03619b6c -> 03a99a40)
_ng3Post:
lis r11, _ng3SkipNow@ha
lwz r12, _ng3SkipNow@l(r11)
cmpwi r12, 0
li r12, 0
stw r12, _ng3SkipNow@l(r11)
bne _ng3Return
lis r12, 0x03a9
ori r12, r12, 0x9a40
mtctr r12
bctr

# present 039d8294: the TV picture's final pass (039d9994); skipped on a frame that wasn't drawn,
# so the TV buffer keeps the last drawn picture and the copy shows it again instead of black
_ng3PresentTv:
lis r11, _ng3PresentSkip@ha
lwz r12, _ng3PresentSkip@l(r11)
lis r11, _ng3PresentNow@ha
stw r12, _ng3PresentNow@l(r11)
cmpwi r12, 0
li r12, 0
lis r11, _ng3PresentSkip@ha
stw r12, _ng3PresentSkip@l(r11)
bne _ng3Return
lis r12, 0x039d
ori r12, r12, 0x9994
mtctr r12
bctr

# present 039d8304: the GamePad picture's final pass (039d9b58)
_ng3PresentDrc:
lis r11, _ng3PresentNow@ha
lwz r12, _ng3PresentNow@l(r11)
cmpwi r12, 0
bne _ng3Return
lis r12, 0x039d
ori r12, r12, 0x9b58
mtctr r12
bctr

# present 039d8354: 'cmpwi r3, 0' before the TV copy (GX2CopyColorBufferToScanBuffer at 039d8368):
# on a frame that wasn't drawn the compare says 'no TV buffer', so nothing is copied and Crema
# (Lab v03.45) keeps the last picture on screen instead of showing an unfinished one
_ng3CopyTvCmp:
lis r11, _ng3PresentNow@ha
lwz r12, _ng3PresentNow@l(r11)
cmpwi r12, 0
bne _ng3ForceEqual
cmpwi r3, 0
blr

# present 039d8370: 'cmpwi r31, 0' before the GamePad copy (039d8380)
_ng3CopyDrcCmp:
lis r11, _ng3PresentNow@ha
lwz r12, _ng3PresentNow@l(r11)
cmpwi r12, 0
bne _ng3ForceEqual
cmpwi r31, 0
blr

_ng3ForceEqual:
cmpw r12, r12
blr

_ng3Return:
blr

0x03502c88 = bla _ng3Pre
0x03502c94 = bla _ng3Scene
0x03502e48 = bla _ng3Post
0x039d8294 = bla _ng3PresentTv
0x039d8304 = bla _ng3PresentDrc
0x039d8354 = bla _ng3CopyTvCmp
0x039d8370 = bla _ng3CopyDrcCmp
