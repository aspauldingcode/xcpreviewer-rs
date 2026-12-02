"""Pure admission grammar shared by portable checks and source lowering; not Swift."""
from fractions import Fraction
import re

COLOR=r'Color\s*\(\s*\.sRGB\s*,\s*red\s*:\s*([01])\s*,\s*green\s*:\s*([01])\s*,\s*blue\s*:\s*([01])\s*,\s*opacity\s*:\s*(0(?:\.[0-9]{1,3})?|1(?:\.0{1,3})?)\s*\)'
SEPARATOR=r'(?:[ \t\r]*;[ \t\r\n]*|[ \t]*\r?\n[ \t\r\n]*)'
GRAMMAR=re.compile(r'\s*ZStack\s*\{\s*'+COLOR+SEPARATOR+COLOR+SEPARATOR+COLOR+r'\s*;?\s*\}\s*\.frame\s*\(\s*width\s*:\s*([0-9]{1,2})\s*,\s*height\s*:\s*([0-9]{1,2})\s*\)\s*(?:\.padding\s*\(\s*([0-9]{1,2})\s*\)\s*)?',re.ASCII)


def parse(source):
    if type(source) is not str or len(source)>4096 or not source.isascii():raise ValueError('Bounded ASCII primary-layer expression required')
    match=GRAMMAR.fullmatch(source)
    if not match:raise ValueError('Unsupported expression outside primary-layer ZStack.frame contract')
    fields=match.groups();order=[];alphas=[0]*3
    for i in range(3):
        channels=list(map(int,fields[i*4:i*4+3]))
        if sum(channels)!=1:raise ValueError('Only explicit sRGB primaries accepted')
        channel=channels.index(1);order.append(channel);alpha=Fraction(fields[i*4+3])*8
        if alpha.denominator!=1:raise ValueError('Only alpha eighths accepted')
        alphas[channel]=int(alpha)
    if order not in ([2,0,1],[1,0,2]):raise ValueError('Supported layer orders blue/red/green or green/red/blue')
    width,height=map(int,fields[12:14]);padding=int(fields[14] or 0)
    config={'width':width,'height':height,'alphas':alphas,'reverse':int(order==[1,0,2])}
    if padding:config.update(width=width+2*padding,height=height+2*padding,padding=padding)
    validate(config);return config


def validate(config):
    if type(config) is not dict or set(config) not in ({'width','height','alphas','reverse'},{'width','height','alphas','reverse','padding'}):raise ValueError('Invalid primary-layer configuration')
    if any(type(config[k]) is not int for k in ('width','height','reverse')) or not(1<=config['width']<=64 and 1<=config['height']<=64 and config['reverse'] in (0,1)):raise ValueError('Invalid primary-layer geometry/order')
    if type(config['alphas']) is not list or len(config['alphas'])!=3 or any(type(a) is not int or not 0<=a<=8 for a in config['alphas']):raise ValueError('Invalid primary-layer alpha values')


    padding=config.get('padding',0)
    if type(padding) is not int or not 0<=padding<=31 or min(config['width'],config['height'])<=2*padding:raise ValueError('Invalid uniform padding or outer extent')
