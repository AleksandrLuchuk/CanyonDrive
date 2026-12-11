#include "../src/raster.hpp"
#include <cassert>

int main(){
    Mesh car("assets/coupe.obj"),canyon("assets/canyon.obj");
    auto rows=timeline();
    assert(rows.size()==240);
    float margin=1, worstGap=0;
    for(const Step& s:rows){
        Camera camera(s.eye,s.view,896,504,43);
        assert(std::abs(length(camera.front)-1)<1e-5f);
        assert(std::abs(dot(camera.front,camera.down))<1e-5f);
        assert(std::abs(dot(camera.right,camera.down))<1e-5f);
        auto model=car.placed(s);
        float contact[4]={100,100,100,100};
        for(size_t i=0;i<model.points.size();++i){
            V world=model.points[i];
            V q=camera.local(world);
            assert(q.z>.18f);
            V pix=camera.screen(q);
            float x=pix.x/camera.w, y=pix.y/camera.h;
            margin=std::min({margin,x,1-x,y,1-y});
            if(car.rotating[i]){
                V p=car.points[i];
                int k=(p.x>0?2:0)+(p.y>0?1:0);
                float a=std::atan2(world.y,world.x);
                float d=std::hypot(world.x,world.y)-32.4f;
                float road=.89f*std::sin(3*a)+.55f*std::sin(2*a)-d*(-.053f+.035f*std::sin(3*a+.5f));
                contact[k]=std::min(contact[k],world.z-road);
            }
        }
        for(float dz:contact){
            worstGap=std::max(worstGap,std::abs(dz));
        }
    }
    assert(margin>.05f && worstGap<.012f);
    std::cout<<"Minimum border fraction: "<<margin<<", maximum tire error: "<<worstGap<<" m\n";

    // При любом порядке вывода выигрывает ближняя грань.
    Camera cam({0,0,0},{0,0,0},64,64,90);
    for(bool reverse:{false,true}){
        Buffer b(cam);
        auto draw=[&](float d){
            triangle(b,{2,2,1/d},{62,2,1/d},{32,62,1/d},
                     [&](int,int,int i,float){b.color[i].x=d;});
        };
        draw(reverse?2:4);
        draw(reverse?4:2);
        assert(b.color[32*64+32].x==2);
    }
    Buffer b(cam);
    int filled=0;
    project(cam,b,{0,-.1f,-1},{-.4f,.2f,1},{.4f,.2f,1},
            [&](int,int,int,float iz){assert(iz>0 && iz<=1/.18f+.001f); ++filled;});
    assert(filled>0);
    std::cout<<"Z-buffer and near clipping OK\n";
}
