"""Check the final oriented tiles against their source after palette conversion."""
import numpy as np
from doctor_sprites import fit_tiles, pack_poses, sprite_choices, vertical_choices


def orient(tile,attr):
    pixels = np.frombuffer(tile,'u1').reshape(8,8)
    return pixels[::(-1 if attr&128 else 1),::(-1 if attr&64 else 1)]


def test_alignment():
    frame = np.zeros((48,40,3),int)
    frame[3:47,2:35,0] = 1
    frame[5:13,10:18,0] = 2
    frame[20,39,0] = 3
    def quantize(rgb):
        return rgb[:,:,0].astype('u1').tobytes(),2
    for layout in (sprite_choices,vertical_choices):
        parts, = pack_poses([layout(frame,quantize,24)])
        out = np.zeros((64,56),int)
        for t,p,y,x in parts:
            out[y+32:y+40,x+28:x+36] += orient(t,p)
        assert np.array_equal(out,np.pad(frame[:,:,0],8))


def test_merge():
    a = np.zeros((8,8),'u1')
    a[2,1:5] = 1
    a[3,1] = 2
    b = a[::-1,::-1].copy()
    b[7,7] = 1
    frames = {0:[(a.tobytes(),2,0,0)],1:[(b.tobytes(),3,0,0)]}
    chosen,ids = fit_tiles(frames,1,[0])
    assert chosen == [a.tobytes()]
    tile,p,_,_ = frames[1][0]
    assert p&3 == 3
    assert np.count_nonzero(orient(chosen[ids[tile]],p)!=b) == 1


if __name__ == '__main__':
    test_alignment()
    test_merge()
    print('Passed strip alignment and protected tile reflection')
