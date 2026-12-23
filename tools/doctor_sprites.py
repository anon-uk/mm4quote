import numpy as np


def pack_poses(poses):
    """Reuse identical strips across poses without moving any visible pixels."""
    packed = [[] for _ in poses]
    for _ in range(4):
        for i, choices in enumerate(poses):
            known = {p[0] for j,parts in enumerate(packed) if j != i for p in parts}

            def cost(parts):
                return len({p[0] for p in parts}-known),len(parts)

            packed[i] = min(([piece for rows in candidate
                              for piece in min(rows,key=cost)] for candidate in reversed(choices)),key=cost)
    return packed


def sprite_choices(frame,quantize,anchor):
    """Try every 8-pixel grid origin, aligning each horizontal strip separately."""
    h,w = frame.shape[:2]
    ys = np.where(frame.max(2)>0)[0]
    choices = []
    for top in range(int(ys.min())-7,int(ys.min())+1):
        parts = []
        for y in range(top,int(ys.max())+1,8):
            strip = np.zeros((8,w+16,3),int)
            strip[max(0,-y):min(8,h-y),8:w+8] = frame[max(y,0):y+8]
            xs = np.where(strip.max(2)>0)[1]
            if not len(xs):
                continue
            rows = []
            for left in range(int(xs.min())-7,int(xs.min())+1):
                row = []
                for x in range(left,int(xs.max())+1,8):
                    sub = strip[:,x:x+8]
                    if sub.any():
                        tile,pal = quantize(sub)
                        if any(tile):
                            row.append((tile,pal,y-anchor,x-8-w//2))
                rows.append(row)
            parts.append(rows)
        choices.append(parts)
    return choices


def vertical_choices(frame,quantize,anchor):
    def transpose(sub):
        return quantize(sub.transpose(1,0,2))
    choices = sprite_choices(frame.transpose(1,0,2),transpose,frame.shape[1]//2)
    return [[[[ (tile,p,x+frame.shape[0]//2-anchor,y) for tile,p,y,x in row]
              for row in rows] for rows in parts] for parts in choices]


def fit_tiles(frames,limit,protected=()):
    """Combine the least different tiles first, keeping key details intact."""
    from collections import Counter
    counts = Counter(t for parts in frames.values() for t,*_ in parts)
    tiles = list(counts)
    ids = np.arange(len(tiles))
    if len(tiles)>limit:
        fixed = {p[0] for i in protected for p in frames[i]}
        v = np.array([list(t) for t in tiles],int)
        # Compare all four OAM orientations. Protect each target from
        # another merge so the per-tile bound also holds in the final ROM.
        variants = v.reshape(-1,8,8)
        errors = []
        for flip in range(4):
            other = variants[:,::-1 if flip&2 else 1,::-1 if flip&1 else 1].reshape(-1,64)
            mask = ((v[:,None]!=0)!=(other[None]!=0)).sum(2)
            error = ((v[:,None]-other[None])**2).sum(2)+mask*2
            error += 6*((v[:,None]==1) & (other[None]>1)).sum(2)
            error[mask>2] = 100000
            errors.append(error)
        costs = np.min(errors,axis=0)*np.array(list(counts.values()))[:,None]
        costs[[t in fixed for t in tiles]] = 100000
        np.fill_diagonal(costs,100000)
        swaps = {}
        for _ in range(len(tiles)-limit):
            a,b = np.unravel_index(costs.argmin(),costs.shape)
            assert costs[a,b]<100000
            ids[a] = b
            swaps[tiles[a]] = 64*int(np.argmin([e[a,b] for e in errors]))
            costs[a,:] = costs[:,a] = costs[b,:] = 100000
        for k,parts in frames.items():
            frames[k] = [(t,p^swaps.get(t,0),y,x) for t,p,y,x in parts]
    selected = sorted(set(ids))
    return [tiles[i] for i in selected],{t:selected.index(i) for t,i in zip(tiles,ids)}
