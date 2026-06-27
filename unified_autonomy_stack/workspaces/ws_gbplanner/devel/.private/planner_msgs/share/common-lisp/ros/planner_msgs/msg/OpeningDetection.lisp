; Auto-generated. Do not edit!


(cl:in-package planner_msgs-msg)


;//! \htmlinclude OpeningDetection.msg.html

(cl:defclass <OpeningDetection> (roslisp-msg-protocol:ros-message)
  ((id
    :reader id
    :initarg :id
    :type cl:integer
    :initform 0)
   (pose
    :reader pose
    :initarg :pose
    :type geometry_msgs-msg:Pose
    :initform (cl:make-instance 'geometry_msgs-msg:Pose)))
)

(cl:defclass OpeningDetection (<OpeningDetection>)
  ())

(cl:defmethod cl:initialize-instance :after ((m <OpeningDetection>) cl:&rest args)
  (cl:declare (cl:ignorable args))
  (cl:unless (cl:typep m 'OpeningDetection)
    (roslisp-msg-protocol:msg-deprecation-warning "using old message class name planner_msgs-msg:<OpeningDetection> is deprecated: use planner_msgs-msg:OpeningDetection instead.")))

(cl:ensure-generic-function 'id-val :lambda-list '(m))
(cl:defmethod id-val ((m <OpeningDetection>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader planner_msgs-msg:id-val is deprecated.  Use planner_msgs-msg:id instead.")
  (id m))

(cl:ensure-generic-function 'pose-val :lambda-list '(m))
(cl:defmethod pose-val ((m <OpeningDetection>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader planner_msgs-msg:pose-val is deprecated.  Use planner_msgs-msg:pose instead.")
  (pose m))
(cl:defmethod roslisp-msg-protocol:serialize ((msg <OpeningDetection>) ostream)
  "Serializes a message object of type '<OpeningDetection>"
  (cl:let* ((signed (cl:slot-value msg 'id)) (unsigned (cl:if (cl:< signed 0) (cl:+ signed 4294967296) signed)))
    (cl:write-byte (cl:ldb (cl:byte 8 0) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) unsigned) ostream)
    )
  (roslisp-msg-protocol:serialize (cl:slot-value msg 'pose) ostream)
)
(cl:defmethod roslisp-msg-protocol:deserialize ((msg <OpeningDetection>) istream)
  "Deserializes a message object of type '<OpeningDetection>"
    (cl:let ((unsigned 0))
      (cl:setf (cl:ldb (cl:byte 8 0) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) unsigned) (cl:read-byte istream))
      (cl:setf (cl:slot-value msg 'id) (cl:if (cl:< unsigned 2147483648) unsigned (cl:- unsigned 4294967296))))
  (roslisp-msg-protocol:deserialize (cl:slot-value msg 'pose) istream)
  msg
)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql '<OpeningDetection>)))
  "Returns string type for a message object of type '<OpeningDetection>"
  "planner_msgs/OpeningDetection")
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'OpeningDetection)))
  "Returns string type for a message object of type 'OpeningDetection"
  "planner_msgs/OpeningDetection")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql '<OpeningDetection>)))
  "Returns md5sum for a message object of type '<OpeningDetection>"
  "4c97e0011d579aff5047c3f6d5ea1035")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql 'OpeningDetection)))
  "Returns md5sum for a message object of type 'OpeningDetection"
  "4c97e0011d579aff5047c3f6d5ea1035")
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql '<OpeningDetection>)))
  "Returns full string definition for message of type '<OpeningDetection>"
  (cl:format cl:nil "int32 id~%geometry_msgs/Pose pose~%================================================================================~%MSG: geometry_msgs/Pose~%# A representation of pose in free space, composed of position and orientation. ~%Point position~%Quaternion orientation~%~%================================================================================~%MSG: geometry_msgs/Point~%# This contains the position of a point in free space~%float64 x~%float64 y~%float64 z~%~%================================================================================~%MSG: geometry_msgs/Quaternion~%# This represents an orientation in free space in quaternion form.~%~%float64 x~%float64 y~%float64 z~%float64 w~%~%~%"))
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql 'OpeningDetection)))
  "Returns full string definition for message of type 'OpeningDetection"
  (cl:format cl:nil "int32 id~%geometry_msgs/Pose pose~%================================================================================~%MSG: geometry_msgs/Pose~%# A representation of pose in free space, composed of position and orientation. ~%Point position~%Quaternion orientation~%~%================================================================================~%MSG: geometry_msgs/Point~%# This contains the position of a point in free space~%float64 x~%float64 y~%float64 z~%~%================================================================================~%MSG: geometry_msgs/Quaternion~%# This represents an orientation in free space in quaternion form.~%~%float64 x~%float64 y~%float64 z~%float64 w~%~%~%"))
(cl:defmethod roslisp-msg-protocol:serialization-length ((msg <OpeningDetection>))
  (cl:+ 0
     4
     (roslisp-msg-protocol:serialization-length (cl:slot-value msg 'pose))
))
(cl:defmethod roslisp-msg-protocol:ros-message-to-list ((msg <OpeningDetection>))
  "Converts a ROS message object to a list"
  (cl:list 'OpeningDetection
    (cl:cons ':id (id msg))
    (cl:cons ':pose (pose msg))
))
