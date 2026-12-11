#pragma once
#include <algorithm>
#include <cmath>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>
#include <stdexcept>

namespace fs = std::filesystem;
constexpr float rad = 3.14159265358979323846f/180;
struct V {
    float x=0, y=0, z=0;
    V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator*(V b) const {return {x*b.x,y*b.y,z*b.z};}
    V operator*(float k) const {return {x*k,y*k,z*k};}
    V operator/(float k) const {return *this*(1/k);}
};
inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline float length(V a){return std::sqrt(dot(a,a));}
inline V unit(V a){return a/std::max(1e-10f,length(a));}
inline V mix(V a,V b,float k){return a+(b-a)*k;}
inline float sat(float k){return std::clamp(k,0.f,1.f);}
inline std::istream& operator>>(std::istream& in,V &v){return in>>v.x>>v.y>>v.z;}

// Столбцы матрицы Rz(yaw) Ry(-pitch) Rx(roll). Базис правый.
struct Basis {
    V forward,left,up;
    explicit Basis(V angles){
        const float y=angles.x*rad,p=angles.y*rad,r=angles.z*rad;
        forward={std::cos(y)*std::cos(p),std::sin(y)*std::cos(p),std::sin(p)};
        V side={-std::sin(y),std::cos(y),0}, vertical=cross(forward,side);
        left=side*std::cos(r)+vertical*std::sin(r);
        up=cross(forward,left);
    }
    V rotate(V v) const {return forward*v.x+left*v.y+up*v.z;}
};
struct Step {
    int index;
    float time;
    V center,angles,light,eye,view;
    float wheel;
};
inline std::ifstream input(const fs::path &path){
    std::ifstream in(path);
    if(!in) throw std::runtime_error("Cannot open "+path.string());
    return in;
}
inline std::vector<Step> timeline(){
    auto in=input("data/timeline.csv");
    std::vector<Step> rows;
    std::string line;
    std::getline(in,line);
    while(std::getline(in,line)){
        std::replace(line.begin(),line.end(),',',' ');
        std::istringstream row(line);
        Step s{};
        if(!(row>>s.index>>s.time>>s.center>>s.angles>>s.light>>s.eye>>s.view>>s.wheel)
            ||s.index!=int(rows.size())||(!rows.empty() && s.time<=rows.back().time))
            throw std::runtime_error("Invalid timeline row "+std::to_string(rows.size()));
        rows.push_back(s);
    }
    if(rows.empty()) throw std::runtime_error("Empty timeline");
    return rows;
}
struct Material {
    V kd{1,1,1};
    float ks=0,ns=1,ke=0;
    bool glass=false, road=false;
};
using Palette=std::unordered_map<std::string,Material>;
inline Palette materials(const fs::path &file){
    auto in=input(file);
    Palette colors;
    std::string line,key,name;
    while(std::getline(in,line)){
        std::istringstream row(line);
        row>>key;
        if(key=="newmtl"){
            row>>name;
            colors[name].glass=name=="Glass";
            colors[name].road=name=="Asphalt";
        }
        if(key=="Kd") row>>colors[name].kd;
        if(key=="Ks") row>>colors[name].ks;
        if(key=="Ns") row>>colors[name].ns;
        if(key=="Ke") row>>colors[name].ke;
    }
    return colors;
}
struct Face {int a,b,c; Material m;};
struct Mesh {
    std::vector<V> points;
    std::vector<Face> faces;
    std::vector<bool> rotating;
    explicit Mesh(const fs::path &file){
        auto in=input(file);
        Palette colors;
        std::string line;
        Material mat;
        bool spinning=false;
        while(std::getline(in,line)){
            std::istringstream row(line);
            std::string op,arg;
            if(!(row>>op)) continue;
            if(op=="mtllib"){row>>arg; colors=materials(file.parent_path()/arg);}
            if(op=="usemtl"){row>>arg; mat=colors.at(arg);}
            if(op=="o"){row>>arg; spinning=arg=="Wheel";}
            if(op=="v"){
                V p;
                if(!(row>>p)) throw std::runtime_error("Invalid vertex");
                points.push_back(p);
                rotating.push_back(false);
            }
            if(op=="f"){
                std::vector<int> ids;
                while(row>>arg && arg[0]!='#'){
                    int k=std::stoi(arg);
                    k=k<0 ? int(points.size())+k : k-1;
                    if(k<0||k>=int(points.size())) throw std::runtime_error("Invalid face");
                    ids.push_back(k);
                    if(spinning) rotating[k]=true;
                }
                for(size_t i=2;i<ids.size();++i) faces.push_back({ids[0],ids[i-1],ids[i],mat});
            }
        }
        if(faces.empty()) throw std::runtime_error("Empty mesh");
    }
    Mesh placed(const Step &s) const {
        Mesh out=*this;
        Basis rotation(s.angles), wheel({0,-s.wheel,0});
        Basis steer({4.82f,0,0});
        V axes[4];
        float travel[4];
        for(int k=0;k<4;++k){
            axes[k]={(k&2)?1.365f:-1.365f,(k&1)?.85f:-.85f,-.32f};
            V hub=rotation.rotate(axes[k])+s.center;
            float a=std::atan2(hub.y,hub.x);
            float offset=std::hypot(hub.x,hub.y)-32.4f;
            float road=.89f*std::sin(3*a)+.55f*std::sin(2*a)
                      -offset*(-.053f+.035f*std::sin(3*a+.5f));
            // Небольшой ход подвески на выпуклых и вогнутых участках.
            float target=road+.36f/rotation.up.z;
            travel[k]=std::clamp(target-hub.z,-.045f,.045f);
        }
        for(size_t i=0;i<points.size();++i){
            V p=points[i];
            if(rotating[i]){
                int k=(p.x>0?2:0)+(p.y>0?1:0);
                V delta=wheel.rotate(p-axes[k]);
                if(p.x>0) delta=steer.rotate(delta);
                p=axes[k]+delta;
                p.z+=travel[k];
            }
            out.points[i]=rotation.rotate(p)+s.center;
        }
        return out;
    }
};
