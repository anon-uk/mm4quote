"""Sprites with more than three colours a tile: a second 8x8 sprite over the first where it matters.

Sprite palette 1 is black, white and cream in every stage (Mega Man's face, the energy bars), so an enemy has nine
colours: those three and the six of palettes 2 and 3. Every source shade gets the nearest of them (CIELAB, Mesen's
palette; PIN overrides). A tile then takes the palette that shows it best, and `overlay` adds sprites in front, each
where it corrects the most, while no scanline holds more than `row` sprites.
"""
import numpy as np
from nes_palette import MESEN, lab

SHARED = (0x0F,0x30,0x37)
LAB = lab(np.array([MESEN[c & 63] for c in range(64)]))


class Colours:
    """six = (palette 2, palette 3), three NES colours each; pin = {source shade: NES colour};
    clear: black is left transparent (black backdrops), else drawn"""
    def __init__(self, two, three, pin={}, clear=True):
        self.palettes = {1: SHARED, 2: tuple(two), 3: tuple(three)}
        self.codes = sorted({c for p in self.palettes.values() for c in p})
        self.pin = {int(k,16): v for k,v in pin.items()}
        self.clear, self.memo = clear, {}
        self.nes = [[15,*two],[15,*three]]

    def shade(self, key):
        """(error in each palette, slot in each palette, NES colour) of one source shade"""
        if key not in self.memo:
            rgb = [key>>16, key>>8 & 255, key & 255]
            d = ((LAB[self.codes]-lab(np.array(rgb)))**2).sum(1)
            goal = self.pin.get(key, self.codes[int(d.argmin())])
            err, slot = [], []
            for p in (1,2,3):
                e = [((LAB[c]-LAB[goal])**2).sum() for c in self.palettes[p]]
                if self.clear:
                    e = [((LAB[0x0F]-LAB[goal])**2).sum(), *e]
                    k = int(np.argmin(e)); slot.append(k)
                else:
                    k = int(np.argmin(e)); slot.append(k+1)
                err.append(e[k])
            self.memo[key] = err, slot, goal
        return self.memo[key]

    def maps(self, rgb):
        """error[3,h,w], slot[3,h,w]; the source's black is transparent"""
        keys = (rgb[...,0].astype(int)<<16)+(rgb[...,1].astype(int)<<8)+rgb[...,2]
        h,w = keys.shape
        err, slot = np.zeros((3,h,w)), np.zeros((3,h,w),'u1')
        for k in np.unique(keys):
            if k:
                e,s,_ = self.shade(int(k)); m = keys == k
                err[:,m] = np.array(e)[:,None]; slot[:,m] = np.array(s)[:,None]
        return err, slot


def box(a):
    """sums of the 8x8 squares of a, by top left corner"""
    s = np.pad(a.cumsum(0).cumsum(1),((1,0),(1,0)))
    return s[8:,8:]-s[:-8,8:]-s[8:,:-8]+s[:-8,:-8]


def pixels(tile, attr=0):
    return np.frombuffer(tile,'u1').reshape(8,8)[::-1 if attr & 128 else 1, ::-1 if attr & 64 else 1]


def canonical(px):
    """(tile, flip): the same tile for all four orientations"""
    return min((v.tobytes(),f) for v,f in [(px,0),(px[:,::-1],64),(px[::-1],128),(px[::-1,::-1],192)])


def convert(rgb, colours, cost=9000, row=8, most=99, low=(0,8), anchor=None, known=(), new=0):
    """[(tile, attributes, y, x)] in OAM order, offsets from the anchor (default the centre).

    cost: what a sprite must gain; row: sprites a scanline; low = (n, r): only r in the lowest n lines, where the
    player stands beside a boss. A tile that is not in `known` costs `new` more: poses then line up on shared tiles."""
    h,w = rgb.shape[:2]; P = 8
    err,slot = colours.maps(rgb)
    solid = rgb.max(2) > 0
    pad = lambda a: np.pad(a,((0,0),(P,P),(P,P)))
    err,slot = pad(err),pad(slot); solid = np.pad(solid,P)
    ys = np.where(solid.any(1))[0]; top,bottom = int(ys[0]),int(ys[-1])+1
    limit = np.full(h+2*P,row); limit[max(0,bottom-low[0]):] = min(row,low[1])
    used = lambda s: (s > 0)
    best = None
    for vertical in (0,1):
        E,S,M,L = (err,slot,solid,limit) if not vertical else (err.transpose(0,2,1),slot.transpose(0,2,1),solid.T,None)
        lines = np.where(M.any(1))[0]; a0,a1 = int(lines[0]),int(lines[-1])+1
        for start in range(max(0,a0-7),a0+1):
            total,parts = 0,[]
            for y in range(start,a1,8):
                strip = M[y:y+8]; xs = np.where(strip.any(0))[0]
                if not len(xs): continue
                choice = None
                for left in range(max(0,int(xs[0])-7),int(xs[0])+1):
                    c,cells = 0,[]
                    for x in range(left,int(xs[-1])+1,8):
                        if not M[y:y+8,x:x+8].any(): continue
                        e = E[:,y:y+8,x:x+8]; one = e.reshape(3,-1).sum(1)
                        pairs = [(np.minimum(e[p],e[q]).sum()+cost,one[p],p) for p in range(3) for q in range(3) if p != q]
                        v,_,p = min([(one[p],one[p],p) for p in range(3)]+pairs)
                        if not S[p,y:y+8,x:x+8].any() and v == one[p]:   # all transparent
                            continue
                        if new:
                            px = np.where(M[y:y+8,x:x+8],S[p,y:y+8,x:x+8],0)
                            if canonical(px.T if vertical else px)[0] not in known: v += new
                        c += v+cost; cells.append((y,x,p))
                    if choice is None or c < choice[0]: choice = c,cells
                total += choice[0]; parts += choice[1]
            if best is None or total < best[0]:
                best = total,[(x,y,p) if vertical else (y,x,p) for y,x,p in parts]
    base = best[1]
    residual = np.zeros(solid.shape); count = np.zeros(solid.shape[0],int); drawn = np.zeros(solid.shape,bool)
    for y,x,p in base:
        residual[y:y+8,x:x+8] = err[p,y:y+8,x:x+8]; count[y:y+8] += 1
    over = []
    while len(over) < most:
        gain = np.maximum(residual-err,0)*((slot > 0)|(residual > 0))
        found = None
        for p in range(3):
            g = box(gain[p])
            full = np.array([(count[y:y+8]+1 > limit[y:y+8]).any() for y in range(g.shape[0])])
            g[full] = -1
            k = int(g.argmax()); y,x = divmod(k,g.shape[1])
            if found is None or g[y,x] > found[0]: found = g[y,x],y,x,p
        g,y,x,p = found
        if g < cost: break
        px = np.where(gain[p,y:y+8,x:x+8] > 0,slot[p,y:y+8,x:x+8],0).astype('u1')
        if not px.any():                        # it only wants black: a shared-palette pixel
            residual[y:y+8,x:x+8] = np.minimum(residual[y:y+8,x:x+8],err[p,y:y+8,x:x+8]); continue
        residual[y:y+8,x:x+8] -= gain[p,y:y+8,x:x+8]*(px > 0)
        count[y:y+8] += 1; over.append((y,x,p,px))
    ay = h//2 if anchor is None else anchor
    out = []
    for y,x,p,px in over[::-1]+[(y,x,p,np.where(solid[y:y+8,x:x+8],slot[p,y:y+8,x:x+8],0)) for y,x,p in base]:
        tile,flip = canonical(px)
        out.append((tile,p+1|flip,y-P-ay,x-P-w//2))
    return out, residual.sum(), int(count.max())


def convert_all(frames, colours, new=3000, passes=2, **options):
    """Sprites for poses that belong together; each pose sees the tiles of the others."""
    done = [[] for _ in frames]
    for _ in range(passes):
        for i,f in enumerate(frames):
            known = {t for j,parts in enumerate(done) if j != i for t,*_ in parts}
            done[i] = convert(f,colours,known=known,new=new,**options)[0]
    return done


# --- tiles: how many there may be, and which 1 KB page each is in ---

class Pose:
    """A source picture and its sprites, to weigh a change of a tile by what the player would see."""
    M = 12
    def __init__(self, rgb, parts, colours, anchor=None, backdrop=0x0F):
        self.parts, self.colours = list(parts), colours
        h,w = rgb.shape[:2]; M = self.M
        self.oy, self.ox = M+(h//2 if anchor is None else anchor), M+w//2
        keys = (rgb[...,0].astype(int)<<16)+(rgb[...,1].astype(int)<<8)+rgb[...,2]
        goal = np.full((h+2*M,w+2*M),-1)
        for k in np.unique(keys):
            if k: goal[M:-M,M:-M][keys == k] = colours.shade(int(k))[2]
        shown = [backdrop,*colours.codes]
        # price[y,x,c]: how wrong colour c looks there; c = 0 is the backdrop
        self.price = np.zeros((*goal.shape,len(shown)))
        for g in np.unique(goal):
            m = goal == g
            if g < 0:
                p = [0]+[((LAB[c]-LAB[backdrop])**2).sum()+(2000 if c != backdrop else 200) for c in colours.codes]
            else:
                p = [((LAB[c]-LAB[g])**2).sum() for c in shown]
                if g != backdrop: p[0] += 2000
            self.price[m] = p
        # a small sprite has few pixels to go by: each counts for more
        self.price *= min(5,max(1,800/max(1,(goal >= 0).sum())))
        self.index = {(q,v): 1+colours.codes.index(c) for q,cs in colours.palettes.items() for v,c in enumerate(cs,1)}

    def layers(self):
        """for each sprite: (64,4) price of each pixel value in the tile's own orientation, less today's price"""
        H,W = self.price.shape[:2]; yy,xx = np.mgrid[:8,:8]
        under = np.zeros((H,W),int); below = []
        for tile,attr,y,x in reversed(self.parts):
            s = np.s_[y+self.oy:y+self.oy+8, x+self.ox:x+self.ox+8]
            below.append(under[s].copy()); px = pixels(tile,attr)
            c = np.array([0]+[self.index[attr & 3,v] for v in (1,2,3)])[px]
            under[s] = np.where(px > 0,c,under[s])
        below.reverse(); covered = np.zeros((H,W),bool); out = []
        for (tile,attr,y,x),b in zip(self.parts,below):
            s = np.s_[y+self.oy:y+self.oy+8, x+self.ox:x+self.ox+8]
            price = self.price[s]; px = pixels(tile,attr)
            t = np.stack([price[yy,xx,b]]+[price[...,self.index[attr & 3,v]] for v in (1,2,3)],2)
            t = t-np.take_along_axis(t,px[...,None].astype(int),2)
            t[covered[s]] = 0; covered[s] |= px > 0
            out.append(t[::-1 if attr & 128 else 1, ::-1 if attr & 64 else 1].reshape(64,4))
        return out

    def trim(self):
        """Leave out sprites of which nothing shows."""
        H,W = self.price.shape[:2]; covered = np.zeros((H,W),bool); out = []
        for part in self.parts:
            tile,attr,y,x = part; s = np.s_[y+self.oy:y+self.oy+8, x+self.ox:x+self.ox+8]
            px = pixels(tile,attr) > 0
            if (px & ~covered[s]).any(): out.append(part)
            covered[s] |= px
        self.parts = out

    def error(self):
        H,W = self.price.shape[:2]; top = np.zeros((H,W),int)
        for tile,attr,y,x in reversed(self.parts):
            s = np.s_[y+self.oy:y+self.oy+8, x+self.ox:x+self.ox+8]; px = pixels(tile,attr)
            c = np.array([0]+[self.index[attr & 3,v] for v in (1,2,3)])[px]
            top[s] = np.where(px > 0,c,top[s])
        return np.take_along_axis(self.price,top[...,None],2).sum()


def reduce_tiles(poses, limit, keep=()):
    """Merge (or drop) the tiles that matter least until `limit` are left besides `keep`; returns the price paid."""
    paid, blank = 0, bytes(64)
    while True:
        uses = {}
        tables = [p.layers() for p in poses]
        for i,p in enumerate(poses):
            for j,(tile,*_) in enumerate(p.parts): uses.setdefault(tile,[]).append((i,j))
        own = [t for t in uses if t not in keep]
        if len(own) <= limit:
            for p in poses: p.trim()
            return paid
        targets = [*uses,*[k for k in keep if k not in uses],blank]
        cost = np.stack([sum(tables[i][j] for i,j in uses[t]) for t in own]).reshape(len(own),-1)
        hot = np.stack([np.eye(4)[pixels(t,f)].reshape(-1) for f in (0,64,128,192) for t in targets])
        total = cost@hot.T
        for a,t in enumerate(own): total[a,[k*len(targets)+targets.index(t) for k in range(4)]] = np.inf
        # several at a time while far from the limit: the cheapest whose poses do not overlap
        done, todo = set(), max(1,(len(own)-limit)//6)
        for k in np.argsort(total,None):
            a,b = divmod(int(k),total.shape[1])
            t,target,flip = own[a],targets[b%len(targets)],(0,64,128,192)[b//len(targets)]
            touched = {i for i,_ in uses[t]}
            if touched & done or target in own and {i for i,_ in uses[target]} & done: continue
            paid += total[a,b]; done |= touched | ({i for i,_ in uses[target]} if target in uses else set())
            for i in touched:
                poses[i].parts = [(target,q ^ flip,y,x) if s == t else (s,q,y,x) for s,q,y,x in poses[i].parts
                                  if not (s == t and target == blank)]
            todo -= 1
            if not todo: break


def paged(groups, fixed, room=32, page=64):
    """groups: lists of poses that share one 1 KB page each; fixed: poses whose tiles are always loaded.
    Returns ([fixed tiles], [[page's tiles], ...]); the poses' tiles are merged where a page is too full."""
    reduce_tiles(fixed,room)
    base = list(dict.fromkeys(t for p in fixed for t,*_ in p.parts))
    where = {}
    for g,poses in enumerate(groups):
        for p in poses:
            for t,*_ in p.parts: where.setdefault(t,set()).add(g)
    shared = sorted((t for t in where if t not in base and len(where[t]) > 1),key=lambda t: -len(where[t]))
    base += shared[:room-len(base)]
    pages = []
    for poses in groups:
        reduce_tiles(poses,page,base)
        pages.append(list(dict.fromkeys(t for p in poses for t,*_ in p.parts if t not in base)))
    return base,pages
