; Auto-generated. Do not edit!


(cl:in-package planner_msgs-msg)


;//! \htmlinclude MultipleOpeningDetections.msg.html

(cl:defclass <MultipleOpeningDetections> (roslisp-msg-protocol:ros-message)
  ((multiple_detections
    :reader multiple_detections
    :initarg :multiple_detections
    :type (cl:vector planner_msgs-msg:OpeningDetection)
   :initform (cl:make-array 0 :element-type 'planner_msgs-msg:OpeningDetection :initial-element (cl:make-instance 'planner_msgs-msg:OpeningDetection))))
)

(cl:defclass MultipleOpeningDetections (<MultipleOpeningDetections>)
  ())

(cl:defmethod cl:initialize-instance :after ((m <MultipleOpeningDetections>) cl:&rest args)
  (cl:declare (cl:ignorable args))
  (cl:unless (cl:typep m 'MultipleOpeningDetections)
    (roslisp-msg-protocol:msg-deprecation-warning "using old message class name planner_msgs-msg:<MultipleOpeningDetections> is deprecated: use planner_msgs-msg:MultipleOpeningDetections instead.")))

(cl:ensure-generic-function 'multiple_detections-val :lambda-list '(m))
(cl:defmethod multiple_detections-val ((m <MultipleOpeningDetections>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader planner_msgs-msg:multiple_detections-val is deprecated.  Use planner_msgs-msg:multiple_detections instead.")
  (multiple_detections m))
(cl:defmethod roslisp-msg-protocol:serialize ((msg <MultipleOpeningDetections>) ostream)
  "Serializes a message object of type '<MultipleOpeningDetections>"
  (cl:let ((__ros_arr_len (cl:length (cl:slot-value msg 'multiple_detections))))
    (cl:write-byte (cl:ldb (cl:byte 8 0) __ros_arr_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) __ros_arr_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) __ros_arr_len) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) __ros_arr_len) ostream))
  (cl:map cl:nil #'(cl:lambda (ele) (roslisp-msg-protocol:serialize ele ostream))
   (cl:slot-value msg 'multiple_detections))
)
(cl:defmethod roslisp-msg-protocol:deserialize ((msg <MultipleOpeningDetections>) istream)
  "Deserializes a message object of type '<MultipleOpeningDetections>"
  (cl:let ((__ros_arr_len 0))
    (cl:setf (cl:ldb (cl:byte 8 0) __ros_arr_len) (cl:read-byte istream))
    (cl:setf (cl:ldb (cl:byte 8 8) __ros_arr_len) (cl:read-byte istream))
    (cl:setf (cl:ldb (cl:byte 8 16) __ros_arr_len) (cl:read-byte istream))
    (cl:setf (cl:ldb (cl:byte 8 24) __ros_arr_len) (cl:read-byte istream))
  (cl:setf (cl:slot-value msg 'multiple_detections) (cl:make-array __ros_arr_len))
  (cl:let ((vals (cl:slot-value msg 'multiple_detections)))
    (cl:dotimes (i __ros_arr_len)
    (cl:setf (cl:aref vals i) (cl:make-instance 'planner_msgs-msg:OpeningDetection))
  (roslisp-msg-protocol:deserialize (cl:aref vals i) istream))))
  msg
)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql '<MultipleOpeningDetections>)))
  "Returns string type for a message object of type '<MultipleOpeningDetections>"
  "planner_msgs/MultipleOpeningDetections")
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'MultipleOpeningDetections)))
  "Returns string type for a message object of type 'MultipleOpeningDetections"
  "planner_msgs/MultipleOpeningDetections")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql '<MultipleOpeningDetections>)))
  "Returns md5sum for a message object of type '<MultipleOpeningDetections>"
  "704cedf574a7313379985d8294647fb4")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql 'MultipleOpeningDetections)))
  "Returns md5sum for a message object of type 'MultipleOpeningDetections"
  "704cedf574a7313379985d8294647fb4")
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql '<MultipleOpeningDetections>)))
  "Returns full string definition for message of type '<MultipleOpeningDetections>"
  (cl:format cl:nil "planner_msgs/OpeningDetection[] multiple_detections~%================================================================================~%MSG: planner_msgs/OpeningDetection~%int32 id~%geometry_msgs/Pose pose~%================================================================================~%MSG: geometry_msgs/Pose~%# A representation of pose in free space, composed of position and orientation. ~%Point position~%Quaternion orientation~%~%================================================================================~%MSG: geometry_msgs/Point~%# This contains the position of a point in free space~%float64 x~%float64 y~%float64 z~%~%================================================================================~%MSG: geometry_msgs/Quaternion~%# This represents an orientation in free space in quaternion form.~%~%float64 x~%float64 y~%float64 z~%float64 w~%~%~%"))
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql 'MultipleOpeningDetections)))
  "Returns full string definition for message of type 'MultipleOpeningDetections"
  (cl:format cl:nil "planner_msgs/OpeningDetection[] multiple_detections~%================================================================================~%MSG: planner_msgs/OpeningDetection~%int32 id~%geometry_msgs/Pose pose~%================================================================================~%MSG: geometry_msgs/Pose~%# A representation of pose in free space, composed of position and orientation. ~%Point position~%Quaternion orientation~%~%================================================================================~%MSG: geometry_msgs/Point~%# This contains the position of a point in free space~%float64 x~%float64 y~%float64 z~%~%================================================================================~%MSG: geometry_msgs/Quaternion~%# This represents an orientation in free space in quaternion form.~%~%float64 x~%float64 y~%float64 z~%float64 w~%~%~%"))
(cl:defmethod roslisp-msg-protocol:serialization-length ((msg <MultipleOpeningDetections>))
  (cl:+ 0
     4 (cl:reduce #'cl:+ (cl:slot-value msg 'multiple_detections) :key #'(cl:lambda (ele) (cl:declare (cl:ignorable ele)) (cl:+ (roslisp-msg-protocol:serialization-length ele))))
))
(cl:defmethod roslisp-msg-protocol:ros-message-to-list ((msg <MultipleOpeningDetections>))
  "Converts a ROS message object to a list"
  (cl:list 'MultipleOpeningDetections
    (cl:cons ':multiple_detections (multiple_detections msg))
))
