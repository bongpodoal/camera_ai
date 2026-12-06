
//
// File main.cpp
//
// Code generated for MATLAB function 'hfi_a9_gps_ros2_node'.
//
// MATLAB Coder version         : 26.2 (R2026b) 22-May-2026
// C/C++ source code generated on : Thu Nov 12 22:44:33 2026
//
#include <thread>
#include <vector>
#include "rclcpp/rclcpp.hpp"
#include "hfi_a9_gps_ros2_node.h"
rclcpp::Node::SharedPtr gNodePtr;
rclcpp::executors::MultiThreadedExecutor::SharedPtr gMultiExec;
bool threadTerminating = false;
void threadFunction(void)
{
    try {
        hfi_a9_gps_ros2_node();
    } catch (std::runtime_error & e) {
        std::cout << "Caught exception: " << e.what() << std::endl;
    } catch (...) {
        std::cout << "Caught unknown exception, terminating the program." << std::endl;
    }
    gMultiExec->cancel();
    gMultiExec->remove_node(gNodePtr);
    threadTerminating = true;
    rclcpp::shutdown();
}
int main(int argc, char * const argv[])
{
    std::vector<char *> args(argv, argv + argc);
    rclcpp::init(static_cast<int>(args.size()), args.data());
    gNodePtr = std::make_shared<rclcpp::Node>("hfi_a9_gps","");
    // Declare parameters if there is any
    gMultiExec = std::make_shared<rclcpp::executors::MultiThreadedExecutor>();
    gMultiExec->add_node(gNodePtr);
    std::thread threadObj(threadFunction);
    gMultiExec->spin();
    if (threadTerminating) {
    threadObj.join();
    }
    return 0;
}
