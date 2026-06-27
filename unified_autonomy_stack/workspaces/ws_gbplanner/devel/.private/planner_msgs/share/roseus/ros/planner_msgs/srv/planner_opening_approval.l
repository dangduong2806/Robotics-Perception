;; Auto-generated. Do not edit!


(when (boundp 'planner_msgs::planner_opening_approval)
  (if (not (find-package "PLANNER_MSGS"))
    (make-package "PLANNER_MSGS"))
  (shadow 'planner_opening_approval (find-package "PLANNER_MSGS")))
(unless (find-package "PLANNER_MSGS::PLANNER_OPENING_APPROVAL")
  (make-package "PLANNER_MSGS::PLANNER_OPENING_APPROVAL"))
(unless (find-package "PLANNER_MSGS::PLANNER_OPENING_APPROVALREQUEST")
  (make-package "PLANNER_MSGS::PLANNER_OPENING_APPROVALREQUEST"))
(unless (find-package "PLANNER_MSGS::PLANNER_OPENING_APPROVALRESPONSE")
  (make-package "PLANNER_MSGS::PLANNER_OPENING_APPROVALRESPONSE"))

(in-package "ROS")





(intern "*KAPPROVED*" (find-package "PLANNER_MSGS::PLANNER_OPENING_APPROVALREQUEST"))
(shadow '*KAPPROVED* (find-package "PLANNER_MSGS::PLANNER_OPENING_APPROVALREQUEST"))
(defconstant planner_msgs::planner_opening_approvalRequest::*KAPPROVED* 0)
(intern "*KREJECTED*" (find-package "PLANNER_MSGS::PLANNER_OPENING_APPROVALREQUEST"))
(shadow '*KREJECTED* (find-package "PLANNER_MSGS::PLANNER_OPENING_APPROVALREQUEST"))
(defconstant planner_msgs::planner_opening_approvalRequest::*KREJECTED* 1)
(intern "*KREEVALUATE*" (find-package "PLANNER_MSGS::PLANNER_OPENING_APPROVALREQUEST"))
(shadow '*KREEVALUATE* (find-package "PLANNER_MSGS::PLANNER_OPENING_APPROVALREQUEST"))
(defconstant planner_msgs::planner_opening_approvalRequest::*KREEVALUATE* 2)

(defun planner_msgs::planner_opening_approvalRequest-to-symbol (const)
  (cond
        ((= const 0) 'planner_msgs::planner_opening_approvalRequest::*kApproved*)
        ((= const 1) 'planner_msgs::planner_opening_approvalRequest::*kRejected*)
        ((= const 2) 'planner_msgs::planner_opening_approvalRequest::*kReEvaluate*)
        (t nil)))

(defclass planner_msgs::planner_opening_approvalRequest
  :super ros::object
  :slots (_approval ))

(defmethod planner_msgs::planner_opening_approvalRequest
  (:init
   (&key
    ((:approval __approval) 0)
    )
   (send-super :init)
   (setq _approval (round __approval))
   self)
  (:approval
   (&optional __approval)
   (if __approval (setq _approval __approval)) _approval)
  (:serialization-length
   ()
   (+
    ;; int32 _approval
    4
    ))
  (:serialize
   (&optional strm)
   (let ((s (if strm strm
              (make-string-output-stream (send self :serialization-length)))))
     ;; int32 _approval
       (write-long _approval s)
     ;;
     (if (null strm) (get-output-stream-string s))))
  (:deserialize
   (buf &optional (ptr- 0))
   ;; int32 _approval
     (setq _approval (sys::peek buf ptr- :integer)) (incf ptr- 4)
   ;;
   self)
  )

(defclass planner_msgs::planner_opening_approvalResponse
  :super ros::object
  :slots ())

(defmethod planner_msgs::planner_opening_approvalResponse
  (:init
   (&key
    )
   (send-super :init)
   self)
  (:serialization-length
   ()
   (+
    0
    ))
  (:serialize
   (&optional strm)
   (let ((s (if strm strm
              (make-string-output-stream (send self :serialization-length)))))
     ;;
     (if (null strm) (get-output-stream-string s))))
  (:deserialize
   (buf &optional (ptr- 0))
   ;;
   self)
  )

(defclass planner_msgs::planner_opening_approval
  :super ros::object
  :slots ())

(setf (get planner_msgs::planner_opening_approval :md5sum-) "fdde2b9024262d710e41f622be38a6ac")
(setf (get planner_msgs::planner_opening_approval :datatype-) "planner_msgs/planner_opening_approval")
(setf (get planner_msgs::planner_opening_approval :request) planner_msgs::planner_opening_approvalRequest)
(setf (get planner_msgs::planner_opening_approval :response) planner_msgs::planner_opening_approvalResponse)

(defmethod planner_msgs::planner_opening_approvalRequest
  (:response () (instance planner_msgs::planner_opening_approvalResponse :init)))

(setf (get planner_msgs::planner_opening_approvalRequest :md5sum-) "fdde2b9024262d710e41f622be38a6ac")
(setf (get planner_msgs::planner_opening_approvalRequest :datatype-) "planner_msgs/planner_opening_approvalRequest")
(setf (get planner_msgs::planner_opening_approvalRequest :definition-)
      "int32 kApproved = 0
int32 kRejected = 1
int32 kReEvaluate = 2

int32 approval

---
")

(setf (get planner_msgs::planner_opening_approvalResponse :md5sum-) "fdde2b9024262d710e41f622be38a6ac")
(setf (get planner_msgs::planner_opening_approvalResponse :datatype-) "planner_msgs/planner_opening_approvalResponse")
(setf (get planner_msgs::planner_opening_approvalResponse :definition-)
      "int32 kApproved = 0
int32 kRejected = 1
int32 kReEvaluate = 2

int32 approval

---
")



(provide :planner_msgs/planner_opening_approval "fdde2b9024262d710e41f622be38a6ac")


