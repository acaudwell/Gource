"""Run from repository root with python3 tests/single-slot.py."""
import pathlib
import subprocess
import tempfile

source = pathlib.Path('src/gource.cpp').read_text()
start = source.index('while(captions.size() > 0) {', source.index('float caption_start_y'))
end = source.index('//reset loop counters', start)
# Exercise the production loop without requiring a display or font files.
program = r'''
#include <list>
#include <cassert>
struct vec2 {float x,y; vec2(float x=0,float y=0):x(x),y(y){}};
int live=0;
struct RCaption {
    int timestamp, id;
    float age=0;
    vec2 pos;
    RCaption(int t,int i): timestamp(t),id(i){++live;}
    ~RCaption(){--live;}
    int getCaption(){return id;}
    vec2 getPos(){return pos;}
    void setPos(vec2 p){pos=p;}
    void logic(float dt){age+=dt;}
    bool isFinished(){return age>=1;}
};
struct {bool single_slot_captions; int caption_offset;} gGourceSettings;
struct {int getWidth(int){return 40;}} fontcaption;
struct {int width;} display={640};
std::list<RCaption*> captions,active_captions;
void frame(int currtime, float dt){
    float caption_start_y=100, caption_height=20;
''' + source[start:end] + r'''
}
int main(){
    for(bool single : {false,true}){
        gGourceSettings.single_slot_captions=single;
        int id=0;
        for(int t : {1,2,3,3,9}) captions.push_back(new RCaption(t,++id));
        frame(1,.25);
        assert(active_captions.size()==1 && live==5);
        frame(2,.25);
        assert(active_captions.size()==(single?1:2));
        assert(active_captions.back()->pos.y==(single?100:80));
        frame(4,.25);
        assert(active_captions.back()->id==4 && captions.size()==1);
        assert(active_captions.size()==(single?1:4));
        assert(live==(single?2:5));
        frame(5,.75);
        assert(active_captions.empty() && live==1);
        frame(9,.25);
        assert(active_captions.front()->id==5);
        frame(10,.75);
        assert(live==0);
    }
}
'''
with tempfile.TemporaryDirectory() as d:
    exe = str(pathlib.Path(d)/'test')
    subprocess.run(['c++','-std=c++11','-fsanitize=address,undefined','-x','c++','-','-o',exe],
                   input=program,text=True,check=True)
    subprocess.run([exe],check=True)
print('PASS: stacking, replacement, simultaneous captions, expiry, future queue, lifetime')
