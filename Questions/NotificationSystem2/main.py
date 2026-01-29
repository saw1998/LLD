from abc import ABC, abstractmethod
from enum import Enum, auto
from typing import List, Dict, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import uuid
import re
import heapq
import time
import threading
from collections import deque
from string import Template


# ==================== ENUMS ====================

class Channel(Enum):
    """Supported notification channels"""
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"


class NotificationStatus(Enum):
    """Delivery status tracking"""
    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    RETRY_SCHEDULED = "retry_scheduled"
    DEAD_LETTER = "dead_letter"  # Permanently failed
    READ = "read"


class Priority(Enum):
    """
    Notification priority levels.
    Lower value = Higher priority (for min-heap)
    """
    CRITICAL = 1   # Security alerts, emergencies
    HIGH = 2       # Important transactional
    MEDIUM = 3     # Regular notifications
    LOW = 4        # Marketing, non-urgent


class NotificationType(Enum):
    """Types of notifications"""
    MARKETING = "marketing"
    TRANSACTIONAL = "transactional"
    SECURITY = "security"
    SYSTEM = "system"
    SOCIAL = "social"


class CircuitState(Enum):
    """Circuit breaker states"""
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if recovered


# ==================== TEMPLATE MANAGEMENT ====================

@dataclass
class NotificationTemplate:
    """Notification template with variable substitution"""
    template_id: str
    name: str
    channel: Channel
    subject_template: str = ""
    body_template: str = ""
    notification_type: NotificationType = NotificationType.TRANSACTIONAL
    default_priority: Priority = Priority.MEDIUM
    
    def render(self, context: Dict[str, Any]) -> Dict[str, str]:
        """Render template with context"""
        subject = Template(self.subject_template).safe_substitute(context)
        body = Template(self.body_template).safe_substitute(context)
        return {"subject": subject, "body": body}


class TemplateRegistry:
    """Centralized template storage"""
    
    def __init__(self):
        self._templates: Dict[str, NotificationTemplate] = {}
    
    def register(self, template: NotificationTemplate):
        self._templates[template.template_id] = template
    
    def get(self, template_id: str) -> Optional[NotificationTemplate]:
        return self._templates.get(template_id)


# ==================== USER & PREFERENCES ====================

@dataclass
class UserPreferences:
    """User notification preferences"""
    enabled_channels: Dict[Channel, bool] = field(default_factory=lambda: {
        Channel.EMAIL: True,
        Channel.SMS: False,
        Channel.PUSH: True,
        Channel.IN_APP: True
    })
    
    enabled_types: Dict[NotificationType, bool] = field(default_factory=lambda: {
        NotificationType.MARKETING: False,
        NotificationType.TRANSACTIONAL: True,
        NotificationType.SECURITY: True,
        NotificationType.SYSTEM: True,
        NotificationType.SOCIAL: True
    })
    
    quiet_hours_start: Optional[int] = None
    quiet_hours_end: Optional[int] = None
    email_address: Optional[str] = None
    phone_number: Optional[str] = None
    device_tokens: List[str] = field(default_factory=list)
    
    def is_channel_enabled(self, channel: Channel) -> bool:
        return self.enabled_channels.get(channel, True)
    
    def is_type_enabled(self, notification_type: NotificationType) -> bool:
        return self.enabled_types.get(notification_type, True)
    
    def is_quiet_hours(self) -> bool:
        if self.quiet_hours_start is None or self.quiet_hours_end is None:
            return False
        current_hour = datetime.now().hour
        if self.quiet_hours_start <= self.quiet_hours_end:
            return self.quiet_hours_start <= current_hour < self.quiet_hours_end
        return current_hour >= self.quiet_hours_start or current_hour < self.quiet_hours_end


@dataclass
class User:
    """User entity"""
    user_id: str
    name: str
    email: str
    phone: Optional[str] = None
    preferences: UserPreferences = field(default_factory=UserPreferences)
    
    def __post_init__(self):
        self.preferences.email_address = self.email
        if self.phone:
            self.preferences.phone_number = self.phone


# ==================== NOTIFICATION ENTITY ====================

@dataclass
class Notification:
    """
    Core notification entity with retry tracking.
    
    Enhanced with:
    - Retry configuration
    - Failure tracking
    - Scheduling support
    """
    notification_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    user_id: str = ""
    channel: Channel = Channel.EMAIL
    notification_type: NotificationType = NotificationType.TRANSACTIONAL
    priority: Priority = Priority.MEDIUM
    
    subject: str = ""
    body: str = ""
    
    # Template reference
    template_id: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)
    
    # Status tracking
    status: NotificationStatus = NotificationStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    scheduled_at: Optional[datetime] = None  # For delayed sending
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    
    # Retry configuration
    retry_count: int = 0
    max_retries: int = 3
    next_retry_at: Optional[datetime] = None
    
    # Error tracking
    error_message: Optional[str] = None
    error_history: List[Dict[str, Any]] = field(default_factory=list)
    
    def __lt__(self, other: 'Notification') -> bool:
        """
        For priority queue comparison.
        Lower priority value = higher priority
        Ties broken by creation time (earlier first)
        """
        if self.priority.value != other.priority.value:
            return self.priority.value < other.priority.value
        return self.created_at < other.created_at
    
    def mark_sent(self):
        self.status = NotificationStatus.SENT
        self.sent_at = datetime.now()
    
    def mark_delivered(self):
        self.status = NotificationStatus.DELIVERED
        self.delivered_at = datetime.now()
    
    def mark_failed(self, error: str):
        """Record failure with history"""
        self.status = NotificationStatus.FAILED
        self.error_message = error
        self.error_history.append({
            "attempt": self.retry_count + 1,
            "error": error,
            "timestamp": datetime.now().isoformat()
        })
    
    def can_retry(self) -> bool:
        return self.retry_count < self.max_retries
    
    def schedule_retry(self, delay_seconds: int):
        """Schedule next retry with delay"""
        self.retry_count += 1
        self.next_retry_at = datetime.now() + timedelta(seconds=delay_seconds)
        self.status = NotificationStatus.RETRY_SCHEDULED
    
    def move_to_dlq(self):
        """Move to dead letter queue"""
        self.status = NotificationStatus.DEAD_LETTER


# ==================== RETRY STRATEGY ====================

class RetryStrategy(ABC):
    """Abstract retry strategy"""
    
    @abstractmethod
    def get_delay(self, attempt: int) -> int:
        """Get delay in seconds for given attempt number"""
        pass
    
    @abstractmethod
    def should_retry(self, notification: Notification, error: str) -> bool:
        """Determine if notification should be retried"""
        pass


class ExponentialBackoffRetry(RetryStrategy):
    """
    Exponential backoff with jitter.
    
    Delay = base_delay * (multiplier ^ attempt) + random_jitter
    
    Example with base=2, multiplier=2:
    - Attempt 1: ~2 seconds
    - Attempt 2: ~4 seconds
    - Attempt 3: ~8 seconds
    """
    
    def __init__(self, base_delay: int = 2, multiplier: int = 2, 
                 max_delay: int = 300, jitter: bool = True):
        self.base_delay = base_delay
        self.multiplier = multiplier
        self.max_delay = max_delay
        self.jitter = jitter
        
        # Non-retryable errors
        self.permanent_errors = [
            "invalid_email",
            "unsubscribed",
            "user_not_found",
            "invalid_phone"
        ]
    
    def get_delay(self, attempt: int) -> int:
        """Calculate delay with exponential backoff"""
        import random
        
        delay = self.base_delay * (self.multiplier ** attempt)
        delay = min(delay, self.max_delay)
        
        if self.jitter:
            # Add ±25% jitter
            jitter_range = delay * 0.25
            delay += random.uniform(-jitter_range, jitter_range)
        
        return int(delay)
    
    def should_retry(self, notification: Notification, error: str) -> bool:
        """Check if error is retryable"""
        # Don't retry permanent errors
        for permanent in self.permanent_errors:
            if permanent in error.lower():
                return False
        
        return notification.can_retry()


class LinearRetry(RetryStrategy):
    """Simple linear retry with fixed delay"""
    
    def __init__(self, delay: int = 60):
        self.delay = delay
    
    def get_delay(self, attempt: int) -> int:
        return self.delay
    
    def should_retry(self, notification: Notification, error: str) -> bool:
        return notification.can_retry()


# ==================== CIRCUIT BREAKER ====================

class CircuitBreaker:
    """
    Circuit breaker pattern for channel failure protection.
    
    States:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Too many failures, reject all requests
    - HALF_OPEN: Testing if service recovered
    
    Edge Cases:
    - Concurrent access (uses lock)
    - Recovery detection
    - Failure threshold tuning
    """
    
    def __init__(self, failure_threshold: int = 5, 
                 recovery_timeout: int = 30,
                 half_open_max_calls: int = 3):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[datetime] = None
        self.half_open_calls = 0
        
        self._lock = threading.Lock()
    
    def can_execute(self) -> bool:
        """Check if request can proceed"""
        with self._lock:
            if self.state == CircuitState.CLOSED:
                return True
            
            if self.state == CircuitState.OPEN:
                # Check if recovery timeout has passed
                if self._should_attempt_recovery():
                    self.state = CircuitState.HALF_OPEN
                    self.half_open_calls = 0
                    print(f"🔄 Circuit breaker: OPEN → HALF_OPEN")
                    return True
                return False
            
            # HALF_OPEN state
            if self.half_open_calls < self.half_open_max_calls:
                self.half_open_calls += 1
                return True
            return False
    
    def record_success(self):
        """Record successful call"""
        with self._lock:
            if self.state == CircuitState.HALF_OPEN:
                self.success_count += 1
                if self.success_count >= self.half_open_max_calls:
                    self._close()
            elif self.state == CircuitState.CLOSED:
                # Reset failure count on success
                self.failure_count = 0
    
    def record_failure(self):
        """Record failed call"""
        with self._lock:
            self.failure_count += 1
            self.last_failure_time = datetime.now()
            
            if self.state == CircuitState.HALF_OPEN:
                self._open()
            elif self.state == CircuitState.CLOSED:
                if self.failure_count >= self.failure_threshold:
                    self._open()
    
    def _should_attempt_recovery(self) -> bool:
        """Check if enough time has passed to attempt recovery"""
        if self.last_failure_time is None:
            return True
        elapsed = (datetime.now() - self.last_failure_time).total_seconds()
        return elapsed >= self.recovery_timeout
    
    def _open(self):
        """Open the circuit"""
        self.state = CircuitState.OPEN
        print(f"🔴 Circuit breaker: OPENED (failures: {self.failure_count})")
    
    def _close(self):
        """Close the circuit"""
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.success_count = 0
        print(f"🟢 Circuit breaker: CLOSED (recovered)")
    
    @property
    def is_open(self) -> bool:
        return self.state == CircuitState.OPEN


# ==================== STRATEGY PATTERN (Channel Handlers) ====================

class NotificationChannel(ABC):
    """Abstract base for notification channels with circuit breaker"""
    
    def __init__(self):
        self.circuit_breaker = CircuitBreaker()
        self._failure_simulator = False  # For testing
    
    @property
    @abstractmethod
    def channel_type(self) -> Channel:
        pass
    
    @abstractmethod
    def _do_send(self, notification: Notification, user: User) -> bool:
        """Actual send implementation"""
        pass
    
    @abstractmethod
    def validate(self, user: User) -> tuple[bool, str]:
        """Validate user can receive via this channel. Returns (valid, error_msg)"""
        pass
    
    def send(self, notification: Notification, user: User) -> bool:
        """
        Send with circuit breaker protection.
        
        Returns: True if successful
        """
        # Check circuit breaker
        if not self.circuit_breaker.can_execute():
            notification.mark_failed(f"Circuit breaker OPEN for {self.channel_type.value}")
            return False
        
        # Validate
        valid, error_msg = self.validate(user)
        if not valid:
            notification.mark_failed(error_msg)
            return False
        
        try:
            notification.status = NotificationStatus.PROCESSING
            success = self._do_send(notification, user)
            
            if success:
                self.circuit_breaker.record_success()
                notification.mark_sent()
                notification.mark_delivered()
                return True
            else:
                self.circuit_breaker.record_failure()
                return False
                
        except Exception as e:
            self.circuit_breaker.record_failure()
            notification.mark_failed(str(e))
            return False
    
    def simulate_failure(self, enable: bool = True):
        """Enable failure simulation for testing"""
        self._failure_simulator = enable


class EmailChannel(NotificationChannel):
    """Email channel with validation"""
    
    @property
    def channel_type(self) -> Channel:
        return Channel.EMAIL
    
    def validate(self, user: User) -> tuple[bool, str]:
        email = user.preferences.email_address
        if not email:
            return False, "invalid_email: No email address"
        
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email):
            return False, "invalid_email: Invalid format"
        
        return True, ""
    
    def _do_send(self, notification: Notification, user: User) -> bool:
        # Simulate failure for testing
        if self._failure_simulator:
            raise Exception("Simulated email server error")
        
        print(f"📧 EMAIL to {user.email}")
        print(f"   Subject: {notification.subject}")
        print(f"   Body: {notification.body[:50]}...")
        return True


class SMSChannel(NotificationChannel):
    """SMS channel with length handling"""
    
    MAX_SMS_LENGTH = 160
    
    @property
    def channel_type(self) -> Channel:
        return Channel.SMS
    
    def validate(self, user: User) -> tuple[bool, str]:
        phone = user.preferences.phone_number
        if not phone:
            return False, "invalid_phone: No phone number"
        
        digits_only = re.sub(r'\D', '', phone)
        if len(digits_only) < 10:
            return False, "invalid_phone: Invalid format"
        
        return True, ""
    
    def _do_send(self, notification: Notification, user: User) -> bool:
        if self._failure_simulator:
            raise Exception("Simulated SMS gateway error")
        
        message = notification.body
        if len(message) > self.MAX_SMS_LENGTH:
            message = message[:self.MAX_SMS_LENGTH - 3] + "..."
        
        print(f"📱 SMS to {user.phone}")
        print(f"   Message: {message}")
        return True


class PushChannel(NotificationChannel):
    """Push notification channel"""
    
    @property
    def channel_type(self) -> Channel:
        return Channel.PUSH
    
    def validate(self, user: User) -> tuple[bool, str]:
        if not user.preferences.device_tokens:
            return False, "no_device_tokens: No devices registered"
        return True, ""
    
    def _do_send(self, notification: Notification, user: User) -> bool:
        if self._failure_simulator:
            raise Exception("Simulated push service error")
        
        for token in user.preferences.device_tokens:
            print(f"🔔 PUSH to device {token[:8]}...")
            print(f"   Title: {notification.subject}")
        return True


class InAppChannel(NotificationChannel):
    """In-app notification storage"""
    
    def __init__(self):
        super().__init__()
        self._notifications: Dict[str, List[Notification]] = {}
    
    @property
    def channel_type(self) -> Channel:
        return Channel.IN_APP
    
    def validate(self, user: User) -> tuple[bool, str]:
        if not user.user_id:
            return False, "user_not_found: Invalid user"
        return True, ""
    
    def _do_send(self, notification: Notification, user: User) -> bool:
        if user.user_id not in self._notifications:
            self._notifications[user.user_id] = []
        
        self._notifications[user.user_id].append(notification)
        print(f"🔵 IN-APP for {user.name}: {notification.subject}")
        return True
    
    def get_unread(self, user_id: str) -> List[Notification]:
        return [n for n in self._notifications.get(user_id, [])
                if n.status != NotificationStatus.READ]


# ==================== FACTORY PATTERN ====================

class NotificationChannelFactory:
    """Factory for notification channels"""
    
    _channels: Dict[Channel, NotificationChannel] = {}
    
    @classmethod
    def register_channel(cls, channel: NotificationChannel):
        cls._channels[channel.channel_type] = channel
        print(f"✓ Registered channel: {channel.channel_type.value}")
    
    @classmethod
    def get_channel(cls, channel_type: Channel) -> Optional[NotificationChannel]:
        return cls._channels.get(channel_type)
    
    @classmethod
    def initialize_default_channels(cls):
        cls.register_channel(EmailChannel())
        cls.register_channel(SMSChannel())
        cls.register_channel(PushChannel())
        cls.register_channel(InAppChannel())


# ==================== PRIORITY QUEUE ====================

class PriorityNotificationQueue:
    """
    Priority-based notification queue using min-heap.
    
    Features:
    - Priority ordering (CRITICAL > HIGH > MEDIUM > LOW)
    - FIFO within same priority (by timestamp)
    - Thread-safe operations
    - Peek without removal
    
    Edge Cases:
    - Empty queue operations
    - Concurrent access
    - Very large queue
    """
    
    def __init__(self, max_size: int = 10000):
        self._heap: List[Notification] = []
        self._max_size = max_size
        self._lock = threading.Lock()
        self._notification_set: set = set()  # For duplicate detection
    
    def push(self, notification: Notification) -> bool:
        """
        Add notification to queue.
        
        Returns: True if added, False if queue full or duplicate
        """
        with self._lock:
            # Check duplicates
            if notification.notification_id in self._notification_set:
                print(f"⚠️ Duplicate notification: {notification.notification_id}")
                return False
            
            # Check capacity
            if len(self._heap) >= self._max_size:
                # If new notification is higher priority than lowest, replace
                if self._heap and notification.priority.value < self._heap[-1].priority.value:
                    removed = heapq.heappop(self._heap)
                    self._notification_set.discard(removed.notification_id)
                else:
                    print(f"⚠️ Queue full, rejecting: {notification.notification_id}")
                    return False
            
            heapq.heappush(self._heap, notification)
            self._notification_set.add(notification.notification_id)
            notification.status = NotificationStatus.QUEUED
            return True
    
    def pop(self) -> Optional[Notification]:
        """Remove and return highest priority notification"""
        with self._lock:
            if not self._heap:
                return None
            notification = heapq.heappop(self._heap)
            self._notification_set.discard(notification.notification_id)
            return notification
    
    def peek(self) -> Optional[Notification]:
        """View highest priority notification without removing"""
        with self._lock:
            return self._heap[0] if self._heap else None
    
    def size(self) -> int:
        """Get queue size"""
        with self._lock:
            return len(self._heap)
    
    def is_empty(self) -> bool:
        """Check if queue is empty"""
        with self._lock:
            return len(self._heap) == 0
    
    def get_by_priority(self) -> Dict[Priority, int]:
        """Get count of notifications by priority"""
        with self._lock:
            counts = {p: 0 for p in Priority}
            for n in self._heap:
                counts[n.priority] += 1
            return counts
    
    def clear(self):
        """Clear the queue"""
        with self._lock:
            self._heap.clear()
            self._notification_set.clear()


# ==================== DEAD LETTER QUEUE ====================

class DeadLetterQueue:
    """
    Stores permanently failed notifications for manual review.
    
    Features:
    - Failure categorization
    - Manual retry capability
    - Expiration/cleanup
    """
    
    def __init__(self, max_size: int = 1000, retention_days: int = 7):
        self._queue: deque = deque(maxlen=max_size)
        self._retention_days = retention_days
        self._lock = threading.Lock()
    
    def add(self, notification: Notification, reason: str):
        """Add failed notification to DLQ"""
        with self._lock:
            notification.move_to_dlq()
            entry = {
                "notification": notification,
                "reason": reason,
                "added_at": datetime.now(),
                "error_history": notification.error_history
            }
            self._queue.append(entry)
            print(f"💀 DLQ: Added {notification.notification_id} - {reason}")
    
    def get_all(self) -> List[Dict]:
        """Get all DLQ entries"""
        with self._lock:
            return list(self._queue)
    
    def get_by_channel(self, channel: Channel) -> List[Dict]:
        """Get DLQ entries by channel"""
        with self._lock:
            return [e for e in self._queue 
                    if e["notification"].channel == channel]
    
    def remove(self, notification_id: str) -> Optional[Notification]:
        """Remove and return notification from DLQ (for manual retry)"""
        with self._lock:
            for i, entry in enumerate(self._queue):
                if entry["notification"].notification_id == notification_id:
                    self._queue.remove(entry)
                    return entry["notification"]
            return None
    
    def cleanup_expired(self) -> int:
        """Remove expired entries"""
        with self._lock:
            cutoff = datetime.now() - timedelta(days=self._retention_days)
            original_size = len(self._queue)
            self._queue = deque(
                [e for e in self._queue if e["added_at"] > cutoff],
                maxlen=self._queue.maxlen
            )
            removed = original_size - len(self._queue)
            if removed:
                print(f"🧹 DLQ cleanup: Removed {removed} expired entries")
            return removed
    
    def size(self) -> int:
        with self._lock:
            return len(self._queue)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get DLQ statistics"""
        with self._lock:
            by_channel = {}
            by_reason = {}
            for entry in self._queue:
                ch = entry["notification"].channel.value
                by_channel[ch] = by_channel.get(ch, 0) + 1
                
                reason = entry["reason"].split(":")[0]
                by_reason[reason] = by_reason.get(reason, 0) + 1
            
            return {
                "total": len(self._queue),
                "by_channel": by_channel,
                "by_reason": by_reason
            }


# ==================== RETRY SCHEDULER ====================

class RetryScheduler:
    """
    Manages retry scheduling for failed notifications.
    
    Features:
    - Scheduled retry queue
    - Retry processing
    - Integration with main queue
    """
    
    def __init__(self, retry_strategy: RetryStrategy):
        self.retry_strategy = retry_strategy
        self._scheduled: List[Notification] = []
        self._lock = threading.Lock()
    
    def schedule_retry(self, notification: Notification, error: str) -> bool:
        """
        Schedule notification for retry if eligible.
        
        Returns: True if scheduled, False if should go to DLQ
        """
        if not self.retry_strategy.should_retry(notification, error):
            return False
        
        delay = self.retry_strategy.get_delay(notification.retry_count)
        notification.schedule_retry(delay)
        
        with self._lock:
            heapq.heappush(self._scheduled, 
                          (notification.next_retry_at, notification))
        
        print(f"🔄 Retry scheduled: {notification.notification_id} "
              f"(attempt {notification.retry_count}, delay {delay}s)")
        return True
    
    def get_due_retries(self) -> List[Notification]:
        """Get notifications ready for retry"""
        with self._lock:
            now = datetime.now()
            due = []
            
            while self._scheduled:
                retry_time, notification = self._scheduled[0]
                if retry_time <= now:
                    heapq.heappop(self._scheduled)
                    notification.status = NotificationStatus.PENDING
                    due.append(notification)
                else:
                    break
            
            return due
    
    def pending_count(self) -> int:
        """Get count of pending retries"""
        with self._lock:
            return len(self._scheduled)


# ==================== DELIVERY TRACKER ====================

class DeliveryTracker:
    """Enhanced delivery tracking with analytics"""
    
    def __init__(self):
        self._notifications: Dict[str, Notification] = {}
        self._user_history: Dict[str, List[str]] = {}
    
    def track(self, notification: Notification):
        self._notifications[notification.notification_id] = notification
        
        if notification.user_id not in self._user_history:
            self._user_history[notification.user_id] = []
        self._user_history[notification.user_id].append(notification.notification_id)
    
    def get_notification(self, notification_id: str) -> Optional[Notification]:
        return self._notifications.get(notification_id)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive delivery statistics"""
        total = len(self._notifications)
        by_status = {}
        by_channel = {}
        by_priority = {}
        total_retries = 0
        
        for n in self._notifications.values():
            by_status[n.status.value] = by_status.get(n.status.value, 0) + 1
            by_channel[n.channel.value] = by_channel.get(n.channel.value, 0) + 1
            by_priority[n.priority.name] = by_priority.get(n.priority.name, 0) + 1
            total_retries += n.retry_count
        
        delivered = by_status.get("delivered", 0)
        failed = by_status.get("failed", 0) + by_status.get("dead_letter", 0)
        
        return {
            "total": total,
            "by_status": by_status,
            "by_channel": by_channel,
            "by_priority": by_priority,
            "success_rate": delivered / total if total > 0 else 0,
            "failure_rate": failed / total if total > 0 else 0,
            "avg_retries": total_retries / total if total > 0 else 0
        }


# ==================== NOTIFICATION SERVICE ====================

class NotificationService:
    """
    Main notification service with priority queue and retry handling.
    
    Features:
    - Priority-based processing
    - Automatic retry with exponential backoff
    - Dead letter queue for permanent failures
    - Circuit breaker per channel
    - Async processing simulation
    """
    
    def __init__(self):
        self.template_registry = TemplateRegistry()
        self.delivery_tracker = DeliveryTracker()
        self._users: Dict[str, User] = {}
        
        # Priority queue
        self.queue = PriorityNotificationQueue()
        
        # Retry handling
        self.retry_strategy = ExponentialBackoffRetry()
        self.retry_scheduler = RetryScheduler(self.retry_strategy)
        
        # Dead letter queue
        self.dlq = DeadLetterQueue()
        
        # Initialize channels
        NotificationChannelFactory.initialize_default_channels()
        
        # Processing flag
        self._processing = False
        self._processor_thread: Optional[threading.Thread] = None
    
    def register_user(self, user: User):
        self._users[user.user_id] = user
        print(f"👤 Registered user: {user.name}")
    
    def get_user(self, user_id: str) -> Optional[User]:
        return self._users.get(user_id)
    
    # -------- SEND METHODS --------
    
    def send(self, user_id: str, channel: Channel,
             subject: str, body: str,
             notification_type: NotificationType = NotificationType.TRANSACTIONAL,
             priority: Priority = Priority.MEDIUM,
             scheduled_at: Optional[datetime] = None) -> Optional[str]:
        """Queue notification for sending"""
        
        user = self.get_user(user_id)
        if not user:
            print(f"❌ User {user_id} not found")
            return None
        
        # Check preferences (critical bypasses)
        if not self._check_preferences(user, channel, notification_type, priority):
            print(f"⏭️ Skipped: User preferences")
            return None
        
        notification = Notification(
            user_id=user_id,
            channel=channel,
            notification_type=notification_type,
            priority=priority,
            subject=subject,
            body=body,
            scheduled_at=scheduled_at
        )
        
        # Add to queue
        if self.queue.push(notification):
            self.delivery_tracker.track(notification)
            print(f"📥 Queued [{priority.name}]: {notification.notification_id}")
            return notification.notification_id
        
        return None
    
    def send_with_template(self, user_id: str, template_id: str,
                            context: Dict[str, Any],
                            priority: Priority = None) -> Optional[str]:
        """Send using template"""
        
        template = self.template_registry.get(template_id)
        if not template:
            print(f"❌ Template {template_id} not found")
            return None
        
        rendered = template.render(context)
        return self.send(
            user_id=user_id,
            channel=template.channel,
            subject=rendered["subject"],
            body=rendered["body"],
            notification_type=template.notification_type,
            priority=priority or template.default_priority
        )
    
    def send_critical(self, user_id: str, channel: Channel,
                       subject: str, body: str) -> Optional[str]:
        """Shortcut for critical priority notifications"""
        return self.send(
            user_id=user_id,
            channel=channel,
            subject=subject,
            body=body,
            notification_type=NotificationType.SECURITY,
            priority=Priority.CRITICAL
        )
    
    # -------- PROCESSING --------
    
    def process_one(self) -> bool:
        """
        Process single highest-priority notification.
        
        Returns: True if notification was processed
        """
        # First check for due retries
        due_retries = self.retry_scheduler.get_due_retries()
        for notification in due_retries:
            self.queue.push(notification)
        
        # Get next notification
        notification = self.queue.pop()
        if not notification:
            return False
        
        # Check if scheduled for future
        if notification.scheduled_at and notification.scheduled_at > datetime.now():
            self.queue.push(notification)
            return False
        
        # Get user and channel
        user = self.get_user(notification.user_id)
        if not user:
            notification.mark_failed("user_not_found")
            self.dlq.add(notification, "user_not_found")
            return True
        
        channel_handler = NotificationChannelFactory.get_channel(notification.channel)
        if not channel_handler:
            notification.mark_failed(f"channel_unavailable: {notification.channel.value}")
            self.dlq.add(notification, "channel_unavailable")
            return True
        
        # Send notification
        print(f"\n📤 Processing [{notification.priority.name}]: {notification.notification_id}")
        success = channel_handler.send(notification, user)
        
        if success:
            print(f"✅ Delivered: {notification.notification_id}")
        else:
            self._handle_failure(notification)
        
        return True
    
    def _handle_failure(self, notification: Notification):
        """Handle failed notification - retry or DLQ"""
        error = notification.error_message or "unknown_error"
        
        # Try to schedule retry
        if self.retry_scheduler.schedule_retry(notification, error):
            return
        
        # Cannot retry - move to DLQ
        self.dlq.add(notification, error)
    
    def process_batch(self, batch_size: int = 10) -> int:
        """Process batch of notifications. Returns count processed."""
        processed = 0
        for _ in range(batch_size):
            if self.process_one():
                processed += 1
            else:
                break
        return processed
    
    def start_processing(self, interval: float = 0.1):
        """Start background processing thread"""
        if self._processing:
            return
        
        self._processing = True
        self._processor_thread = threading.Thread(
            target=self._processing_loop,
            args=(interval,),
            daemon=True
        )
        self._processor_thread.start()
        print("🚀 Started notification processor")
    
    def stop_processing(self):
        """Stop background processing"""
        self._processing = False
        if self._processor_thread:
            self._processor_thread.join(timeout=2)
        print("🛑 Stopped notification processor")
    
    def _processing_loop(self, interval: float):
        """Background processing loop"""
        while self._processing:
            self.process_one()
            time.sleep(interval)
    
    # -------- PREFERENCE CHECK --------
    
    def _check_preferences(self, user: User, channel: Channel,
                            notification_type: NotificationType,
                            priority: Priority) -> bool:
        """Check user preferences (critical bypasses all)"""
        if priority == Priority.CRITICAL:
            return True
        
        prefs = user.preferences
        
        if not prefs.is_channel_enabled(channel):
            return False
        
        if not prefs.is_type_enabled(notification_type):
            return False
        
        if priority.value > Priority.HIGH.value and prefs.is_quiet_hours():
            return False
        
        return True
    
    # -------- MANUAL RETRY FROM DLQ --------
    
    def retry_from_dlq(self, notification_id: str) -> bool:
        """Manually retry a notification from DLQ"""
        notification = self.dlq.remove(notification_id)
        if not notification:
            print(f"❌ Notification {notification_id} not found in DLQ")
            return False
        
        # Reset status and retry count
        notification.status = NotificationStatus.PENDING
        notification.retry_count = 0
        notification.error_message = None
        
        # Re-queue with high priority
        notification.priority = Priority.HIGH
        
        if self.queue.push(notification):
            print(f"🔄 Re-queued from DLQ: {notification_id}")
            return True
        return False
    
    # -------- STATISTICS --------
    
    def get_queue_stats(self) -> Dict[str, Any]:
        """Get queue statistics"""
        return {
            "queue_size": self.queue.size(),
            "by_priority": self.queue.get_by_priority(),
            "pending_retries": self.retry_scheduler.pending_count(),
            "dlq_size": self.dlq.size()
        }
    
    def get_full_stats(self) -> Dict[str, Any]:
        """Get comprehensive statistics"""
        delivery_stats = self.delivery_tracker.get_stats()
        queue_stats = self.get_queue_stats()
        dlq_stats = self.dlq.get_stats()
        
        return {
            "delivery": delivery_stats,
            "queue": queue_stats,
            "dlq": dlq_stats
        }


# ==================== DEMO / TESTING ====================

if __name__ == "__main__":
    print("=" * 70)
    print("ENHANCED NOTIFICATION SYSTEM - PRIORITY & RETRY DEMO")
    print("=" * 70)
    
    # Initialize service
    service = NotificationService()
    
    # Register templates
    service.template_registry.register(NotificationTemplate(
        template_id="order_confirm",
        name="Order Confirmation",
        channel=Channel.EMAIL,
        subject_template="Order #${order_id} Confirmed!",
        body_template="Hi ${name}, your order is confirmed!",
        default_priority=Priority.HIGH
    ))
    
    # Register users
    user1 = User("user_001", "Alice", "alice@example.com", "+1234567890")
    user1.preferences.device_tokens = ["device_abc123"]
    
    user2 = User("user_002", "Bob", "bob@example.com")
    user2.preferences.enabled_channels[Channel.SMS] = True
    user2.preferences.phone_number = "+1987654321"
    
    service.register_user(user1)
    service.register_user(user2)
    
    # -------- DEMO 1: Priority-based sending --------
    print("\n" + "=" * 50)
    print("DEMO 1: Priority Queue Processing")
    print("=" * 50)
    
    # Queue notifications with different priorities
    service.send("user_001", Channel.EMAIL, "Low priority", "Marketing email", 
                 NotificationType.MARKETING, Priority.LOW)
    
    service.send("user_001", Channel.PUSH, "Medium priority", "Regular update",
                 NotificationType.TRANSACTIONAL, Priority.MEDIUM)
    
    service.send("user_001", Channel.EMAIL, "High priority", "Order shipped!",
                 NotificationType.TRANSACTIONAL, Priority.HIGH)
    
    service.send_critical("user_001", Channel.EMAIL,
                          "🚨 CRITICAL: Security Alert", 
                          "Unusual login detected!")
    
    print(f"\nQueue status: {service.get_queue_stats()}")
    
    # Process in priority order
    print("\n--- Processing in Priority Order ---")
    while not service.queue.is_empty():
        service.process_one()
    
    # -------- DEMO 2: Retry mechanism --------
    print("\n" + "=" * 50)
    print("DEMO 2: Retry with Exponential Backoff")
    print("=" * 50)
    
    # Enable failure simulation on email channel
    email_channel = NotificationChannelFactory.get_channel(Channel.EMAIL)
    email_channel.simulate_failure(True)
    
    # Send notification that will fail
    nid = service.send("user_001", Channel.EMAIL, "Will fail", "This will fail",
                       priority=Priority.HIGH)
    
    # Process - will fail and schedule retry
    service.process_one()
    
    print(f"\nPending retries: {service.retry_scheduler.pending_count()}")
    print(f"DLQ size: {service.dlq.size()}")
    
    # Simulate passage of time and retry
    print("\n--- Simulating retry after delay ---")
    time.sleep(0.5)  # Wait a bit
    
    # Fix the channel
    email_channel.simulate_failure(False)
    
    # Force retry by getting due retries
    # (In real scenario, background processor would handle this)
    due = service.retry_scheduler.get_due_retries()
    for notification in due:
        service.queue.push(notification)
    
    if not service.queue.is_empty():
        service.process_one()
    
    # -------- DEMO 3: Circuit Breaker --------
    print("\n" + "=" * 50)
    print("DEMO 3: Circuit Breaker Pattern")
    print("=" * 50)
    
    # Get SMS channel and simulate failures
    sms_channel = NotificationChannelFactory.get_channel(Channel.SMS)
    sms_channel.simulate_failure(True)
    
    print("Triggering multiple failures to open circuit...")
    for i in range(6):
        service.send("user_002", Channel.SMS, f"Test {i}", "Body",
                     priority=Priority.HIGH)
        service.process_one()
    
    print(f"\nCircuit state: {sms_channel.circuit_breaker.state.value}")
    
    # Try to send while circuit is open
    print("\n--- Sending while circuit is OPEN ---")
    service.send("user_002", Channel.SMS, "Should be blocked", "Body",
                 priority=Priority.CRITICAL)
    service.process_one()
    
    # -------- DEMO 4: Dead Letter Queue --------
    print("\n" + "=" * 50)
    print("DEMO 4: Dead Letter Queue")
    print("=" * 50)
    
    print(f"\nDLQ Statistics: {service.dlq.get_stats()}")
    
    # Get DLQ entries
    dlq_entries = service.dlq.get_all()
    print(f"\nDLQ Entries ({len(dlq_entries)}):")
    for entry in dlq_entries[:3]:
        n = entry["notification"]
        print(f"  - {n.notification_id}: {n.channel.value} - {entry['reason']}")
        print(f"    Error history: {len(n.error_history)} attempts")
    
    # -------- DEMO 5: Full Statistics --------
    print("\n" + "=" * 50)
    print("DEMO 5: Full System Statistics")
    print("=" * 50)
    
    stats = service.get_full_stats()
    print(f"\nDelivery Stats:")
    print(f"  Total: {stats['delivery']['total']}")
    print(f"  Success Rate: {stats['delivery']['success_rate']:.1%}")
    print(f"  By Priority: {stats['delivery']['by_priority']}")
    
    print(f"\nQueue Stats:")
    print(f"  Current Size: {stats['queue']['queue_size']}")
    print(f"  Pending Retries: {stats['queue']['pending_retries']}")
    
    print(f"\nDLQ Stats:")
    print(f"  Total: {stats['dlq']['total']}")
    print(f"  By Reason: {stats['dlq']['by_reason']}")