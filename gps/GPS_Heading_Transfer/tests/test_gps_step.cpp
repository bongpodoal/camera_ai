#include "hfi_gps_step.h"
#include "hfi_a9_gps_ros2_node_internal_types.h"
#include <cassert>
#include <cmath>
#include <iostream>
static b_struct_T sample(c_struct_T& s,double t,double east) {
 return hfi_gps_step(s,t,0.0,east/6378137.0*180.0/3.141592653589793,0.03,true,false,0.0);
}
int main(){
 c_struct_T a{}; assert(sample(a,1,0).statusCode==1); assert(sample(a,2,0.6).statusCode==1); auto v=sample(a,3,1.2); assert(v.valid && std::abs(v.headingRad)<1e-9 && std::abs(v.baselineM-1.2)<1e-9);
 c_struct_T b{}; sample(b,1,0); assert(sample(b,3,0.249).statusCode==10);
 c_struct_T c{}; sample(c,1,0); assert(sample(c,3,0.26).statusCode==11);
 c_struct_T f{}; sample(f,1,0); assert(sample(f,3,0.5001/3.6*2).valid);
 c_struct_T g{}; sample(g,1,0); assert(sample(g,3.5,0.30).statusCode==11);
 c_struct_T d{}; sample(d,1,0); assert(sample(d,4,1.5).statusCode==9);
 c_struct_T e{}; sample(e,1,0); assert(sample(e,3,0).statusCode==10);
 std::cout << "PASS: 2s window, 0.25m baseline, 0.5km/h speed gate, interval rejection, stationary rejection\n";
}
