#pragma once
#include "scene.hpp"

// Экранные координаты хранятся в x,y, обратная глубина в z.
struct Camera {
    V eye,right,down,front;
    int w,h;
    float focus;
    Camera(V pos,V angles,int width,int height,float fov):eye(pos),w(width),h(height){
        Basis basis(angles);
        right=basis.left*(-1);
        down=basis.up*(-1);
        front=basis.forward;
        focus=.5f*h/std::tan(fov*rad*.5f);
    }
    V local(V p) const {
        V d=p-eye;
        return {dot(d,right),dot(d,down),dot(d,front)};
    }
    V screen(V q) const {
        float k=1/q.z;
        return {.5f*w+focus*q.x*k,.5f*h+focus*q.y*k,k};
    }
    V ray(float x,float y) const {
        return front+right*((x+.5f-w*.5f)/focus)+down*((y+.5f-h*.5f)/focus);
    }
};

struct Buffer {
    int w,h;
    std::vector<float> depth;
    std::vector<V> color;
    explicit Buffer(const Camera& cam,bool rgb=true):
        w(cam.w),h(cam.h),depth(w*h,0),color(rgb?w*h:0){}
};

inline float edge(V a,V b,float x,float y){
    return (b.x-a.x)*(y-a.y)-(b.y-a.y)*(x-a.x);
}

// Барицентрические веса. По экранным координатам линейно меняется 1/z.
template<class Paint>
void triangle(Buffer &img,V a,V b,V c,const Paint &paint){
    float area=edge(a,b,c.x,c.y);
    if(std::abs(area)<1e-6f) return;
    if(area<0){std::swap(b,c);area=-area;}
    int x0=std::max(0,int(std::ceil(std::min({a.x,b.x,c.x})-.5f)));
    int y0=std::max(0,int(std::ceil(std::min({a.y,b.y,c.y})-.5f)));
    int x1=std::min(img.w-1,int(std::floor(std::max({a.x,b.x,c.x})-.5f)));
    int y1=std::min(img.h-1,int(std::floor(std::max({a.y,b.y,c.y})-.5f)));
    float inv=1/area;
    for(int y=y0;y<=y1;++y){
        for(int x=x0;x<=x1;++x){
            float u=edge(b,c,x+.5f,y+.5f), v=edge(c,a,x+.5f,y+.5f), w=edge(a,b,x+.5f,y+.5f);
            if(u<0||v<0||w<0) continue;
            int i=y*img.w+x;
            float iz=(a.z*u+b.z*v+c.z*w)*inv;
            if(iz>img.depth[i]){
                img.depth[i]=iz;
                paint(x,y,i,iz);
            }
        }
    }
}

// Сазерленд — Ходжман для ближней плоскости. Из треугольника может выйти четырёхугольник.
template<class Paint>
void project(const Camera &cam,Buffer &img,V a,V b,V c,const Paint &paint){
    constexpr float nearZ=.18f;
    V poly[4],src[3]={a,b,c};
    int n=0;
    for(int i=0;i<3;++i){
        V p=src[i], q=src[(i+1)%3];
        if(p.z>=nearZ) poly[n++]=p;
        if((p.z>=nearZ)!=(q.z>=nearZ))
            poly[n++]=mix(p,q,(nearZ-p.z)/(q.z-p.z));
    }
    for(int i=0;i<n;++i) poly[i]=cam.screen(poly[i]);
    for(int i=2;i<n;++i) triangle(img,poly[0],poly[i-1],poly[i],paint);
}
