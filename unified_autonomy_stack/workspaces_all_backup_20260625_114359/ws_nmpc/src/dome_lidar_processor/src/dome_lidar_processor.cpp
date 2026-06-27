#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/point_cloud2.hpp>
#include <sensor_msgs/msg/image.hpp>
#include <pcl_conversions/pcl_conversions.h>
#include <pcl/point_cloud.h>
#include <pcl/point_types.h>
#include <cv_bridge/cv_bridge.h>
#include <opencv2/opencv.hpp>
#include <Eigen/Dense>
#include <cmath>

class DomeLidarProcessor : public rclcpp::Node {
public:
    DomeLidarProcessor() : Node("dome_lidar_processor") {
        // Declare and load parameters
        this->declare_parameter<std::string>("input_topic", "/rslidar_points");
        this->declare_parameter<std::string>("frame_id", "rslidar");
        this->declare_parameter<double>("slice_thickness", 90.0);
        this->declare_parameter<double>("center_elevation", 0.0);
        this->declare_parameter<double>("fill_value", 0.0);
        this->declare_parameter<bool>("stretch_to_full", false);
        this->declare_parameter<double>("max_range", 5.0);
        this->declare_parameter<bool>("use_intermediate_upsampling", false);
        this->declare_parameter<double>("min_range_threshold", 0.3);
        
        this->get_parameter("input_topic", input_topic_);
        this->get_parameter("frame_id", frame_id_);
        this->get_parameter("slice_thickness", slice_thickness_);
        this->get_parameter("center_elevation", center_elevation_);
        this->get_parameter("fill_value", fill_value_);
        this->get_parameter("stretch_to_full", stretch_to_full_);
        this->get_parameter("max_range", max_range_);
        this->get_parameter("use_intermediate_upsampling", use_intermediate_upsampling_);
        this->get_parameter("min_range_threshold", min_range_threshold_);
        
        // Image sizes
        range_128x64_size_ = cv::Size(64, 32);
        range_256x128_size_ = cv::Size(256, 128);
        range_512x128_size_ = cv::Size(512, 128);
        
        // Angular ranges (in degrees)
        azimuth_range_ = std::make_pair(-90.0, 89.0);
        elevation_range_ = std::make_pair(-45.0, 45.0);
        
        // Pre-compute transformation matrices
        T_drone_to_lidar_ << 0,  0, -1,
                             0, 1,  0,
                            1,  0,  0;
        
        T_lidar_to_drone_ << 0,  0, 1,
                             0, 1,  0,
                            -1,  0,  0;

        // T_lidar_to_drone_ << 1,  0,  0,
        //                      0,  1,  0,
        //                      0,  0,  1;
        
        // T_drone_to_lidar_ << 1,  0,  0,
        //                      0,  1,  0,
        //                      0,  0,  1;
        
        // Publishers
        pub_slice_pointcloud_ = this->create_publisher<sensor_msgs::msg::PointCloud2>(
            "slice_pointcloud", 2);
        pub_range_128x64_ = this->create_publisher<sensor_msgs::msg::Image>(
            "range_128x64", 2);
        pub_range_256x128_ = this->create_publisher<sensor_msgs::msg::Image>(
            "range_256x128", 2);
        pub_range_512x128_ = this->create_publisher<sensor_msgs::msg::Image>(
            "range_512x128", 2);
        
        // Subscriber
        sub_pointcloud_ = this->create_subscription<sensor_msgs::msg::PointCloud2>(
            input_topic_, 1, 
            std::bind(&DomeLidarProcessor::pointcloudCallback, this, std::placeholders::_1));
        
        RCLCPP_INFO(this->get_logger(), "DomeLidarProcessor initialized");
        RCLCPP_INFO(this->get_logger(), "  Input topic: %s", input_topic_.c_str());
        RCLCPP_INFO(this->get_logger(), "  Slice extraction: %.1f° ± %.1f° (total %.1f°)", 
                    center_elevation_, slice_thickness_/2, slice_thickness_);
        RCLCPP_INFO(this->get_logger(), "  Elevation range for range image: [%.1f, %.1f]°", 
                    elevation_range_.first, elevation_range_.second);
        RCLCPP_INFO(this->get_logger(), "  Stretch to full: %s", stretch_to_full_ ? "true" : "false");
        RCLCPP_INFO(this->get_logger(), "  Use intermediate upsampling: %s", 
                    use_intermediate_upsampling_ ? "true (128x64->256x128)" : "false (direct 256x128)");
    }

private:
    void pointcloudCallback(const sensor_msgs::msg::PointCloud2::SharedPtr msg) {
        auto start_time = this->now();

        // std::cout << "Received point cloud with " << msg->width * msg->height << " points." << std::endl;
        
        // Convert ROS PointCloud2 to PCL
        pcl::PointCloud<pcl::PointXYZ>::Ptr cloud(new pcl::PointCloud<pcl::PointXYZ>);
        pcl::fromROSMsg(*msg, *cloud);
        
        if (cloud->empty()) {
            RCLCPP_WARN(this->get_logger(), "Received empty point cloud");
            return;
        }
        
        int input_points = cloud->size();
        
        // Transform from lidar frame to drone frame
        pcl::PointCloud<pcl::PointXYZ>::Ptr cloud_drone(new pcl::PointCloud<pcl::PointXYZ>);
        transformPointCloud(cloud, cloud_drone, T_lidar_to_drone_);
        
        // Extract vertical slice
        pcl::PointCloud<pcl::PointXYZ>::Ptr sliced_cloud(new pcl::PointCloud<pcl::PointXYZ>);
        extractVerticalSlice(cloud_drone, sliced_cloud);
        
        if (sliced_cloud->empty()) {
            RCLCPP_WARN(this->get_logger(), "No points in slice after filtering");
            return;
        }
        
        // Transform sliced points back to lidar frame for publishing
        pcl::PointCloud<pcl::PointXYZ>::Ptr sliced_cloud_lidar(new pcl::PointCloud<pcl::PointXYZ>);
        transformPointCloud(sliced_cloud, sliced_cloud_lidar, T_drone_to_lidar_);
        
        // Create range images based on upsampling mode
        cv::Mat range_128x64, range_256x128, range_512x128;
        
        if (use_intermediate_upsampling_) {
            // Method 1: Create 128x64, then upsample to 256x128
            range_128x64 = createRangeImage(sliced_cloud, range_128x64_size_);
            range_256x128 = upsampleRangeImage(range_128x64, range_256x128_size_);
        } else {
            // Method 2: Create 256x128 directly
            range_256x128 = createRangeImage(sliced_cloud, range_256x128_size_);
        }

        range_256x128.setTo(0, range_256x128 < min_range_threshold_);
        
        // Create final 512x128 image
        if (stretch_to_full_) {
            // Stretch to full 512x128 without padding
            range_512x128 = upsampleRangeImage(range_256x128, range_512x128_size_);
        } else {
            // Pad with fill_value on sides
            range_512x128 = padRangeImage(range_256x128, range_512x128_size_);
        }
        
        // Publish results
        std_msgs::msg::Header header;
        header.stamp = msg->header.stamp;
        header.frame_id = frame_id_;
        
        publishPointCloud(sliced_cloud_lidar, header);
        
        if (use_intermediate_upsampling_) {
            publishRangeImages(header, range_128x64, range_256x128, range_512x128);
        } else {
            publishRangeImages(header, cv::Mat(), range_256x128, range_512x128);
        }
    }
    
    void transformPointCloud(const pcl::PointCloud<pcl::PointXYZ>::Ptr& cloud_in,
                            pcl::PointCloud<pcl::PointXYZ>::Ptr& cloud_out,
                            const Eigen::Matrix3f& transform) {
        cloud_out->resize(cloud_in->size());
        cloud_out->header = cloud_in->header;
        
        for (size_t i = 0; i < cloud_in->size(); ++i) {
            Eigen::Vector3f pt_in(cloud_in->points[i].x, 
                                 cloud_in->points[i].y, 
                                 cloud_in->points[i].z);
            Eigen::Vector3f pt_out = transform * pt_in;
            
            cloud_out->points[i].x = pt_out(0);
            cloud_out->points[i].y = pt_out(1);
            cloud_out->points[i].z = pt_out(2);
        }
    }
    
    void extractVerticalSlice(const pcl::PointCloud<pcl::PointXYZ>::Ptr& cloud_in,
                             pcl::PointCloud<pcl::PointXYZ>::Ptr& cloud_out) {
        // Compute elevation bounds in radians
        double el_min_rad = (center_elevation_ - slice_thickness_ / 2.0) * M_PI / 180.0;
        double el_max_rad = (center_elevation_ + slice_thickness_ / 2.0) * M_PI / 180.0;
        
        cloud_out->clear();
        cloud_out->header = cloud_in->header;
        
        for (const auto& pt : cloud_in->points) {
            double xy_dist = std::sqrt(pt.x * pt.x + pt.y * pt.y);
            double elevation = std::atan2(pt.z, xy_dist);
            
            if (elevation >= el_min_rad && elevation <= el_max_rad) {
                cloud_out->points.push_back(pt);
            }
        }
    }
    
    cv::Mat createRangeImage(const pcl::PointCloud<pcl::PointXYZ>::Ptr& cloud, 
                            const cv::Size& size) {
        cv::Mat range_image = cv::Mat::zeros(size.height, size.width, CV_32F);
        
        if (cloud->empty()) {
            return range_image;
        }
        
        // Track min/max azimuth for logging
        double min_azimuth_deg = 180.0;
        double max_azimuth_deg = -180.0;
        
        // Convert angular ranges to radians
        double az_min_rad = azimuth_range_.first * M_PI / 180.0;
        double az_max_rad = azimuth_range_.second * M_PI / 180.0;
        double el_min_rad = elevation_range_.first * M_PI / 180.0;
        double el_max_rad = elevation_range_.second * M_PI / 180.0;
        
        // Initialize with infinity for minimum distance calculation
        range_image.setTo(std::numeric_limits<float>::infinity());
        
        for (const auto& pt : cloud->points) {
            // Check for NaN or invalid points
            if(!std::isfinite(pt.x) || !std::isfinite(pt.y) || !std::isfinite(pt.z)) {
                continue;  // Skip invalid points
            }
            
            // Calculate spherical coordinates
            double azimuth = std::atan2(pt.y, pt.x);
            double xy_dist = std::sqrt(pt.x * pt.x + pt.y * pt.y);
            double elevation = std::atan2(pt.z, xy_dist);
            double range_dist = std::sqrt(pt.x * pt.x + pt.y * pt.y + pt.z * pt.z);
            if(range_dist > max_range_) {
                range_dist = max_range_;
            }
            
            // Track azimuth range
            double azimuth_deg = azimuth * 180.0 / M_PI;
            min_azimuth_deg = std::min(min_azimuth_deg, azimuth_deg);
            max_azimuth_deg = std::max(max_azimuth_deg, azimuth_deg);
            
            // Normalize to [0, 1]
            double u = (azimuth - az_min_rad) / (az_max_rad - az_min_rad);
            double v = (elevation - el_min_rad) / (el_max_rad - el_min_rad);
            
            // Convert to pixel coordinates
            int px = static_cast<int>(u * (size.width - 1));
            int py = static_cast<int>((1.0 - v) * (size.height - 1));
            
            // Check bounds and keep minimum distance
            if (px >= 0 && px < size.width && py >= 0 && py < size.height) {
                if (range_dist < range_image.at<float>(py, px)) {
                    range_image.at<float>(py, px) = range_dist;
                }
            }
        }
        
        // Replace infinity with 0
        range_image.setTo(0, range_image == std::numeric_limits<float>::infinity());
        
        // Flip horizontally (left becomes right)
        cv::Mat flipped_image;
        cv::flip(range_image, flipped_image, 1);
        
        return flipped_image;
    }
    
    cv::Mat upsampleRangeImage(const cv::Mat& range_image, const cv::Size& target_size) {
        cv::Mat upsampled;
        cv::resize(range_image, upsampled, target_size, 0, 0, cv::INTER_NEAREST);
        return upsampled;
    }
    
    cv::Mat padRangeImage(const cv::Mat& range_image, const cv::Size& target_size) {
        int total_padding = target_size.width - range_image.cols;
        int left_pad = total_padding / 2;
        int right_pad = total_padding - left_pad;
        
        cv::Mat padded;
        cv::copyMakeBorder(range_image, padded, 
                          0, 0, left_pad, right_pad,
                          cv::BORDER_CONSTANT, cv::Scalar(fill_value_));
        
        return padded;
    }
    
    void publishPointCloud(const pcl::PointCloud<pcl::PointXYZ>::Ptr& cloud,
                          const std_msgs::msg::Header& header) {
        sensor_msgs::msg::PointCloud2 msg;
        pcl::toROSMsg(*cloud, msg);
        msg.header = header;
        pub_slice_pointcloud_->publish(msg);
    }
    
    void publishRangeImages(const std_msgs::msg::Header& header,
                           const cv::Mat& range_128x64,
                           const cv::Mat& range_256x128,
                           const cv::Mat& range_512x128) {
        // Publish 128x64 only if using intermediate upsampling
        if (!range_128x64.empty()) {
            sensor_msgs::msg::Image::SharedPtr msg_128x64 = 
                cv_bridge::CvImage(header, "32FC1", range_128x64).toImageMsg();
            // pub_range_128x64_->publish(*msg_128x64);
        }
        
        // Publish 256x128
        sensor_msgs::msg::Image::SharedPtr msg_256x128 = 
            cv_bridge::CvImage(header, "32FC1", range_256x128).toImageMsg();
        // pub_range_256x128_->publish(*msg_256x128);
        
        // Publish 512x128
        sensor_msgs::msg::Image::SharedPtr msg_512x128 = 
            cv_bridge::CvImage(header, "32FC1", range_512x128).toImageMsg();
        pub_range_512x128_->publish(*msg_512x128);
    }
    
    // ROS handles
    rclcpp::Subscription<sensor_msgs::msg::PointCloud2>::SharedPtr sub_pointcloud_;
    rclcpp::Publisher<sensor_msgs::msg::PointCloud2>::SharedPtr pub_slice_pointcloud_;
    rclcpp::Publisher<sensor_msgs::msg::Image>::SharedPtr pub_range_128x64_;
    rclcpp::Publisher<sensor_msgs::msg::Image>::SharedPtr pub_range_256x128_;
    rclcpp::Publisher<sensor_msgs::msg::Image>::SharedPtr pub_range_512x128_;
    
    // Parameters
    std::string input_topic_;
    std::string frame_id_;
    double slice_thickness_;
    double center_elevation_;
    double fill_value_;
    double max_range_;
    bool stretch_to_full_;
    bool use_intermediate_upsampling_;
    double min_range_threshold_;
    
    cv::Size range_128x64_size_;
    cv::Size range_256x128_size_;
    cv::Size range_512x128_size_;
    
    std::pair<double, double> azimuth_range_;
    std::pair<double, double> elevation_range_;
    
    Eigen::Matrix3f T_lidar_to_drone_;
    Eigen::Matrix3f T_drone_to_lidar_;
};

int main(int argc, char** argv) {
    rclcpp::init(argc, argv);
    
    auto node = std::make_shared<DomeLidarProcessor>();
    
    RCLCPP_INFO(node->get_logger(), "Dome lidar processor ready. Waiting for point clouds...");
    
    rclcpp::spin(node);
    rclcpp::shutdown();
    
    return 0;
}