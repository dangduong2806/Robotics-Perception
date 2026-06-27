;; Auto-generated. Do not edit!


(when (boundp 'planner_msgs::MultipleOpeningDetections)
  (if (not (find-package "PLANNER_MSGS"))
    (make-package "PLANNER_MSGS"))
  (shadow 'MultipleOpeningDetections (find-package "PLANNER_MSGS")))
(unless (find-package "PLANNER_MSGS::MULTIPLEOPENINGDETECTIONS")
  (make-package "PLANNER_MSGS::MULTIPLEOPENINGDETECTIONS"))

(in-package "ROS")
;;//! \htmlinclude MultipleOpeningDetections.msg.html


(defclass planner_msgs::MultipleOpeningDetections
  :super ros::object
  :slots (_multiple_detections ))

(defmethod planner_msgs::MultipleOpeningDetections
  (:init
   (&key
    ((:multiple_detections __multiple_detections) ())
    )
   (send-super :init)
   (setq _multiple_detections __multiple_detections)
   self)
  (:multiple_detections
   (&rest __multiple_detections)
   (if (keywordp (car __multiple_detections))
       (send* _multiple_detections __multiple_detections)
     (progn
       (if __multiple_detections (setq _multiple_detections (car __multiple_detections)))
       _multiple_detections)))
  (:serialization-length
   ()
   (+
    ;; planner_msgs/OpeningDetection[] _multiple_detections
    (apply #'+ (send-all _multiple_detections :serialization-length)) 4
    ))
  (:serialize
   (&optional strm)
   (let ((s (if strm strm
              (make-string-output-stream (send self :serialization-length)))))
     ;; planner_msgs/OpeningDetection[] _multiple_detections
     (write-long (length _multiple_detections) s)
     (dolist (elem _multiple_detections)
       (send elem :serialize s)
       )
     ;;
     (if (null strm) (get-output-stream-string s))))
  (:deserialize
   (buf &optional (ptr- 0))
   ;; planner_msgs/OpeningDetection[] _multiple_detections
   (let (n)
     (setq n (sys::peek buf ptr- :integer)) (incf ptr- 4)
     (setq _multiple_detections (let (r) (dotimes (i n) (push (instance planner_msgs::OpeningDetection :init) r)) r))
     (dolist (elem- _multiple_detections)
     (send elem- :deserialize buf ptr-) (incf ptr- (send elem- :serialization-length))
     ))
   ;;
   self)
  )

(setf (get planner_msgs::MultipleOpeningDetections :md5sum-) "704cedf574a7313379985d8294647fb4")
(setf (get planner_msgs::MultipleOpeningDetections :datatype-) "planner_msgs/MultipleOpeningDetections")
(setf (get planner_msgs::MultipleOpeningDetections :definition-)
      "planner_msgs/OpeningDetection[] multiple_detections
================================================================================
MSG: planner_msgs/OpeningDetection
int32 id
geometry_msgs/Pose pose
================================================================================
MSG: geometry_msgs/Pose
# A representation of pose in free space, composed of position and orientation. 
Point position
Quaternion orientation

================================================================================
MSG: geometry_msgs/Point
# This contains the position of a point in free space
float64 x
float64 y
float64 z

================================================================================
MSG: geometry_msgs/Quaternion
# This represents an orientation in free space in quaternion form.

float64 x
float64 y
float64 z
float64 w

")



(provide :planner_msgs/MultipleOpeningDetections "704cedf574a7313379985d8294647fb4")


