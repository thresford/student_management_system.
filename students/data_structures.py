from collections import deque


class Node:
    """Node for Linked List"""

    def __init__(self, student):
        self.student = student
        self.next = None
        self.prev = None


class LinkedList:
    """Doubly Linked List for dynamic student storage"""

    def __init__(self):
        self.head = None
        self.tail = None
        self.size = 0

    def add(self, student):
        """Add student to the end of linked list"""
        new_node = Node(student)
        if not self.head:
            self.head = new_node
            self.tail = new_node
        else:
            new_node.prev = self.tail
            self.tail.next = new_node
            self.tail = new_node
        self.size += 1
        return True

    def search_by_id(self, student_id):
        """Search student by ID"""
        current = self.head
        while current:
            if current.student.student_id == student_id:
                return current.student
            current = current.next
        return None

    def remove(self, student_id):
        """Remove student from linked list"""
        current = self.head
        while current:
            if current.student.student_id == student_id:
                if current.prev:
                    current.prev.next = current.next
                else:
                    self.head = current.next

                if current.next:
                    current.next.prev = current.prev
                else:
                    self.tail = current.prev

                self.size -= 1
                return True
            current = current.next
        return False

    def get_all(self):
        """Get all students as list"""
        students = []
        current = self.head
        while current:
            students.append(current.student)
            current = current.next
        return students

    def clear(self):
        """Clear all nodes"""
        self.head = None
        self.tail = None
        self.size = 0


class Stack:
    """Stack for undo functionality"""

    def __init__(self):
        self.items = []

    def push(self, item):
        """Push item to stack"""
        self.items.append(item)

    def pop(self):
        """Pop item from stack"""
        if self.items:
            return self.items.pop()
        return None

    def peek(self):
        """View top item"""
        if self.items:
            return self.items[-1]
        return None

    def is_empty(self):
        return len(self.items) == 0

    def size(self):
        return len(self.items)

    def clear(self):
        self.items = []


class Queue:
    """Queue for registration processing"""

    def __init__(self):
        self.items = deque()

    def enqueue(self, item):
        """Add item to queue"""
        self.items.append(item)

    def dequeue(self):
        """Remove and return item from queue"""
        if self.items:
            return self.items.popleft()
        return None

    def is_empty(self):
        return len(self.items) == 0

    def size(self):
        return len(self.items)

    def get_all(self):
        return list(self.items)

    def clear(self):
        self.items.clear()

    def remove_value(self, value):
        """Remove all occurrences of value (e.g. student_id) while preserving order."""
        self.items = deque(x for x in self.items if x != value)


# Global data structure manager
class StudentDataStructures:
    def __init__(self):
        self.linked_list = LinkedList()
        self.undo_stack = Stack()
        self.registration_queue = Queue()
        self.initialized = False

    def initialize_from_db(self):
        """Load confirmed students into linked list; rebuild queue from pending DB rows."""
        if not self.initialized:
            from .models import Student

            self.linked_list.clear()
            self.registration_queue.clear()

            for student in Student.objects.filter(registration_confirmed=True):
                self.linked_list.add(student)
            for student in Student.objects.filter(registration_confirmed=False).order_by('created_at'):
                self.registration_queue.enqueue(student.student_id)
            self.initialized = True

    def enqueue_registration(self, student_id):
        """Place a new registration request in the queue (FIFO). Stores Student ID string."""
        self.registration_queue.enqueue(student_id)

    def remove_registration_id(self, student_id):
        """Remove a pending registration from the queue (e.g. delete before confirm)."""
        self.registration_queue.remove_value(student_id)

    def delete_student(self, student):
        """Delete student from all structures"""
        # Push to undo stack first
        self.undo_stack.push({
            'student_id': student.student_id,
            'name': student.name,
            'program': student.program,
            'year': student.year,
            'registration_confirmed': student.registration_confirmed,
        })
        # Remove from structures
        if student.registration_confirmed:
            self.linked_list.remove(student.student_id)
        else:
            self.registration_queue.remove_value(student.student_id)

    def undo_delete(self):
        """Undo last delete operation"""
        deleted_data = self.undo_stack.pop()
        if deleted_data:
            return deleted_data
        return None

    def search_by_id(self, student_id):
        """Search by ID using linked list traversal."""
        return self.linked_list.search_by_id(student_id)

    def get_queue_size(self):
        return self.registration_queue.size()

    def get_linked_list_size(self):
        return self.linked_list.size

    def process_queue(self):
        """Dequeue next registration (returns Student ID string)."""
        if not self.registration_queue.is_empty():
            return self.registration_queue.dequeue()
        return None


# Create global instance
student_data_structures = StudentDataStructures()