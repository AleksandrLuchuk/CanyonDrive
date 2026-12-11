#include "raster.hpp"
#include <iomanip>

Camera lightCamera(V light,V center){
    V d=unit(center-light);
    return Camera(light,{std::atan2(d.y,d.x)/rad,std::asin(d.z)/rad,0},1536,1536,27);
}

struct Shadows {
    Camera cam;
    Buffer map;
    explicit Shadows(const Step& s):cam(lightCamera(s.light,s.center)),map(cam,false){}
    void draw(const Mesh& mesh){
        for(const Face& f:mesh.faces){
            if(f.m.ke>.5f) continue;
            V a=cam.local(mesh.points[f.a]),b=cam.local(mesh.points[f.b]),c=cam.local(mesh.points[f.c]);
            project(cam,map,a,b,c,[](int,int,int,float){});
        }
    }
    float visibility(V world,float bias) const {
        V p=cam.local(world);
        if(p.z<=0) return 1;
        V q=cam.screen(p);
        int x=int(q.x),y=int(q.y);
        if(x<1||x>=map.w-1||y<1||y>=map.h-1) return 1;
        float result=0;
        for(int j=-1;j<=1;++j)
            for(int i=-1;i<=1;++i)
                result+=map.depth[(y+j)*map.w+x+i]*(p.z-bias)<=1 ? 1.f : 0.f;
        return result/9;
    }
};

const V haze{1,.884f,.746f};
V sky(V ray,V sun){
    float z=sat(ray.z), u=sat(dot(ray,sun));
    V low=mix(haze,{.28f,.702f,.89f},sat(z*4.8f));
    V col=mix(low,{.11f,.41f,.73f},sat((z-.21f)*1.6f));
    return col+V{1,.73f,.45f}*(.29f*std::pow(u,9.f)+.8f*std::pow(u,340.f));
}

struct Pass {
    Camera cam;
    Buffer img;
    const Shadows& shadows;
    const Step& s;
    V sun;
    Basis car;
    Pass(const Step& row,int w,int h,const Shadows& shadow):
        cam(row.eye,row.view,w,h,43),img(cam),shadows(shadow),s(row),
        sun(unit(s.light-s.eye)),car(row.angles){
        for(int y=0;y<h;++y) for(int x=0;x<w;++x)
            img.color[y*w+x]=sky(unit(cam.ray(x,y)),sun);
    }

    void draw(const Mesh& mesh){
        const Camera& view=cam;
        std::vector<V> local;
        local.reserve(mesh.points.size());
        for(V p:mesh.points) local.push_back(view.local(p));
        for(const Face& f:mesh.faces){
            V a=local[f.a], b=local[f.b], c=local[f.c];
            if(std::max({a.z,b.z,c.z})<.18f) continue;
            V A=mesh.points[f.a], B=mesh.points[f.b], C=mesh.points[f.c];
            V P=(A+B+C)/3, N=unit(cross(B-A,C-A));
            V E=unit(view.eye-P), L=unit(s.light-P);
            if(dot(E,N)<0) N=N*(-1);
            float diffuse=sat(dot(N,L));
            float spec=diffuse>0 ? f.m.ks*std::pow(sat(dot(N,unit(L+E))),f.m.ns) : 0;
            float atten=1.18f/(1+.000018f*dot(s.light-P,s.light-P));
            V ambient=f.m.kd*V{.54f,.61f,.69f}*(1+.24f*N.z);
            V direct=(f.m.kd*(.64f*diffuse)+V{spec,spec,spec})*V{1,.91f,.76f}*atten;
            float fog=1-std::exp(-.014f*std::max(0.f,length(P-view.eye)-10));
            V mist=mix({.976f,.632f,.541f},haze,.4f*sat(dot(E*(-1),sun)+.4f));
            float bias=std::min(1.5f,.036f+.097f*(1-diffuse)/std::max(.1f,diffuse));
            project(cam,img,a,b,c,[&](int x,int y,int i,float iz){
                float visible=1;
                if(diffuse>0 && f.m.ke<.5f && iz>.036f)
                    visible=shadows.visibility(view.eye+view.ray(x,y)/iz,bias);
                V rgb=mix(ambient+direct*visible,f.m.kd,f.m.ke);
                if(f.m.road){
                    // Контактная тень возле шин под днищем.
                    V d=view.eye+view.ray(x,y)/iz-s.center;
                    float dx=std::max(0.f,std::abs(dot(d,car.forward))-1.56f);
                    float dy=std::max(0.f,std::abs(dot(d,car.left))-.79f);
                    rgb=rgb*(.41f+.59f*sat(2.45f*dx*dx+5*dy*dy));
                }
                if(f.m.glass){
                    V D=unit(view.ray(x,y));
                    V R=D-N*(2*dot(D,N));
                    float edgeGlow=std::pow(1-sat(-dot(D,N)),3.f);
                    rgb=mix(rgb,sky(R,sun),.18f+.4f*edgeGlow);
                }
                img.color[i]=mix(rgb,mist,fog*(1-f.m.ke*.71f));
            });
        }
    }
};

void save(const Buffer &img,int factor,const fs::path &path){
    std::ofstream file(path,std::ios::binary);
    file<<"P6\n"<<img.w/factor<<" "<<img.h/factor<<"\n255\n";
    for(int y=0;y<img.h;y+=factor) for(int x=0;x<img.w;x+=factor){
        V v;
        for(int dy=0;dy<factor;++dy) for(int dx=0;dx<factor;++dx)
            v=v+img.color[(y+dy)*img.w+x+dx];
        v=v/float(factor*factor);
        for(float c:{v.x,v.y,v.z}) file.put(char(int(255*sat(c)+.5f)));
    }
    file.close();
    if(!file) throw std::runtime_error("Failed to write frame");
}

int main(int argc,char** argv) try {
    if(argc!=6) throw std::runtime_error("Usage: render FIRST END WIDTH HEIGHT SSAA");
    int first=std::stoi(argv[1]), end=std::stoi(argv[2]);
    int w=std::stoi(argv[3]),h=std::stoi(argv[4]),ss=std::stoi(argv[5]);
    auto rows=timeline();
    if(first<0||end>int(rows.size())||first>=end||w<1||h<1||ss<1||ss>4||w>4096||h>4096)
        throw std::runtime_error("Invalid frame range or resolution");
    Mesh car("assets/coupe.obj"),land("assets/canyon.obj");
    fs::create_directories("build/frames");
    for(int i=first;i<end;++i){
        const Step& s=rows[i];
        Mesh obj=car.placed(s);
        Shadows shadows(s);
        shadows.draw(land);
        shadows.draw(obj);
        Pass mainView(s,w*ss,h*ss,shadows);
        mainView.draw(land);
        mainView.draw(obj);
        std::ostringstream name;
        name<<"build/frames/"<<std::setw(4)<<std::setfill('0')<<i<<".ppm";
        save(mainView.img,ss,name.str());
    }
    return 0;
} catch(const std::exception& e){
    std::cerr<<e.what()<<"\n";
    return 1;
}
