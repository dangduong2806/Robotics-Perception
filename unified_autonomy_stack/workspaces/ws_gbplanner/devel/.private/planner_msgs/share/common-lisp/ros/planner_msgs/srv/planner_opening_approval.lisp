; Auto-generated. Do not edit!


(cl:in-package planner_msgs-srv)


;//! \htmlinclude planner_opening_approval-request.msg.html

(cl:defclass <planner_opening_approval-request> (roslisp-msg-protocol:ros-message)
  ((approval
    :reader approval
    :initarg :approval
    :type cl:integer
    :initform 0))
)

(cl:defclass planner_opening_approval-request (<planner_opening_approval-request>)
  ())

(cl:defmethod cl:initialize-instance :after ((m <planner_opening_approval-request>) cl:&rest args)
  (cl:declare (cl:ignorable args))
  (cl:unless (cl:typep m 'planner_opening_approval-request)
    (roslisp-msg-protocol:msg-deprecation-warning "using old message class name planner_msgs-srv:<planner_opening_approval-request> is deprecated: use planner_msgs-srv:planner_opening_approval-request instead.")))

(cl:ensure-generic-function 'approval-val :lambda-list '(m))
(cl:defmethod approval-val ((m <planner_opening_approval-request>))
  (roslisp-msg-protocol:msg-deprecation-warning "Using old-style slot reader planner_msgs-srv:approval-val is deprecated.  Use planner_msgs-srv:approval instead.")
  (approval m))
(cl:defmethod roslisp-msg-protocol:symbol-codes ((msg-type (cl:eql '<planner_opening_approval-request>)))
    "Constants for message type '<planner_opening_approval-request>"
  '((:KAPPROVED . 0)
    (:KREJECTED . 1)
    (:KREEVALUATE . 2))
)
(cl:defmethod roslisp-msg-protocol:symbol-codes ((msg-type (cl:eql 'planner_opening_approval-request)))
    "Constants for message type 'planner_opening_approval-request"
  '((:KAPPROVED . 0)
    (:KREJECTED . 1)
    (:KREEVALUATE . 2))
)
(cl:defmethod roslisp-msg-protocol:serialize ((msg <planner_opening_approval-request>) ostream)
  "Serializes a message object of type '<planner_opening_approval-request>"
  (cl:let* ((signed (cl:slot-value msg 'approval)) (unsigned (cl:if (cl:< signed 0) (cl:+ signed 4294967296) signed)))
    (cl:write-byte (cl:ldb (cl:byte 8 0) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 8) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 16) unsigned) ostream)
    (cl:write-byte (cl:ldb (cl:byte 8 24) unsigned) ostream)
    )
)
(cl:defmethod roslisp-msg-protocol:deserialize ((msg <planner_opening_approval-request>) istream)
  "Deserializes a message object of type '<planner_opening_approval-request>"
    (cl:let ((unsigned 0))
      (cl:setf (cl:ldb (cl:byte 8 0) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 8) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 16) unsigned) (cl:read-byte istream))
      (cl:setf (cl:ldb (cl:byte 8 24) unsigned) (cl:read-byte istream))
      (cl:setf (cl:slot-value msg 'approval) (cl:if (cl:< unsigned 2147483648) unsigned (cl:- unsigned 4294967296))))
  msg
)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql '<planner_opening_approval-request>)))
  "Returns string type for a service object of type '<planner_opening_approval-request>"
  "planner_msgs/planner_opening_approvalRequest")
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'planner_opening_approval-request)))
  "Returns string type for a service object of type 'planner_opening_approval-request"
  "planner_msgs/planner_opening_approvalRequest")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql '<planner_opening_approval-request>)))
  "Returns md5sum for a message object of type '<planner_opening_approval-request>"
  "fdde2b9024262d710e41f622be38a6ac")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql 'planner_opening_approval-request)))
  "Returns md5sum for a message object of type 'planner_opening_approval-request"
  "fdde2b9024262d710e41f622be38a6ac")
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql '<planner_opening_approval-request>)))
  "Returns full string definition for message of type '<planner_opening_approval-request>"
  (cl:format cl:nil "int32 kApproved = 0~%int32 kRejected = 1~%int32 kReEvaluate = 2~%~%int32 approval~%~%~%~%"))
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql 'planner_opening_approval-request)))
  "Returns full string definition for message of type 'planner_opening_approval-request"
  (cl:format cl:nil "int32 kApproved = 0~%int32 kRejected = 1~%int32 kReEvaluate = 2~%~%int32 approval~%~%~%~%"))
(cl:defmethod roslisp-msg-protocol:serialization-length ((msg <planner_opening_approval-request>))
  (cl:+ 0
     4
))
(cl:defmethod roslisp-msg-protocol:ros-message-to-list ((msg <planner_opening_approval-request>))
  "Converts a ROS message object to a list"
  (cl:list 'planner_opening_approval-request
    (cl:cons ':approval (approval msg))
))
;//! \htmlinclude planner_opening_approval-response.msg.html

(cl:defclass <planner_opening_approval-response> (roslisp-msg-protocol:ros-message)
  ()
)

(cl:defclass planner_opening_approval-response (<planner_opening_approval-response>)
  ())

(cl:defmethod cl:initialize-instance :after ((m <planner_opening_approval-response>) cl:&rest args)
  (cl:declare (cl:ignorable args))
  (cl:unless (cl:typep m 'planner_opening_approval-response)
    (roslisp-msg-protocol:msg-deprecation-warning "using old message class name planner_msgs-srv:<planner_opening_approval-response> is deprecated: use planner_msgs-srv:planner_opening_approval-response instead.")))
(cl:defmethod roslisp-msg-protocol:serialize ((msg <planner_opening_approval-response>) ostream)
  "Serializes a message object of type '<planner_opening_approval-response>"
)
(cl:defmethod roslisp-msg-protocol:deserialize ((msg <planner_opening_approval-response>) istream)
  "Deserializes a message object of type '<planner_opening_approval-response>"
  msg
)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql '<planner_opening_approval-response>)))
  "Returns string type for a service object of type '<planner_opening_approval-response>"
  "planner_msgs/planner_opening_approvalResponse")
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'planner_opening_approval-response)))
  "Returns string type for a service object of type 'planner_opening_approval-response"
  "planner_msgs/planner_opening_approvalResponse")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql '<planner_opening_approval-response>)))
  "Returns md5sum for a message object of type '<planner_opening_approval-response>"
  "fdde2b9024262d710e41f622be38a6ac")
(cl:defmethod roslisp-msg-protocol:md5sum ((type (cl:eql 'planner_opening_approval-response)))
  "Returns md5sum for a message object of type 'planner_opening_approval-response"
  "fdde2b9024262d710e41f622be38a6ac")
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql '<planner_opening_approval-response>)))
  "Returns full string definition for message of type '<planner_opening_approval-response>"
  (cl:format cl:nil "~%~%"))
(cl:defmethod roslisp-msg-protocol:message-definition ((type (cl:eql 'planner_opening_approval-response)))
  "Returns full string definition for message of type 'planner_opening_approval-response"
  (cl:format cl:nil "~%~%"))
(cl:defmethod roslisp-msg-protocol:serialization-length ((msg <planner_opening_approval-response>))
  (cl:+ 0
))
(cl:defmethod roslisp-msg-protocol:ros-message-to-list ((msg <planner_opening_approval-response>))
  "Converts a ROS message object to a list"
  (cl:list 'planner_opening_approval-response
))
(cl:defmethod roslisp-msg-protocol:service-request-type ((msg (cl:eql 'planner_opening_approval)))
  'planner_opening_approval-request)
(cl:defmethod roslisp-msg-protocol:service-response-type ((msg (cl:eql 'planner_opening_approval)))
  'planner_opening_approval-response)
(cl:defmethod roslisp-msg-protocol:ros-datatype ((msg (cl:eql 'planner_opening_approval)))
  "Returns string type for a service object of type '<planner_opening_approval>"
  "planner_msgs/planner_opening_approval")