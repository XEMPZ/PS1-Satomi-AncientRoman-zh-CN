from revision import *
dual.update({0x3c48:'真刺眼！',0x3c58:'是漩涡！',0x3c6c:'千万不要用！',0x3c80:'天下第一不是梦！',0x3c98:'真受不了！',0x3cac:'要变成吹牛王了！',0x28a0:'伊佐木鱼',0x28c0:'竹荚鱼干',0x28d0:'荣螺',0x2a40:'山口团子',0x835ec:'大风剑',0x83724:'传送术'})
for i,grade in enumerate('初级 中级 高级 强力 超级 神圣'.split()):
 dual[0x83694+i*24]=grade+'治疗'
