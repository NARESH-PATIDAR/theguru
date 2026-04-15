from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib import messages
from .models import (
    Heading, ClassName, Subject, Chapter, ContentCategory,
    TitleClass, TitleClassSubject, TitleClassSubChapter,
    TitleClassSubChapterCategory, MCQ, ShortAnswer, DetailedAnswer,
    TrueOrFalse, FillInTheBlanks, Notes, ChapterContent, ContactMessage
)


def index(request):
    return render(request, 'educational/index.html')


def home(request):
    headings = Heading.objects.all()
    context = {'headings': headings}
    return render(request, 'educational/home.html', context)


def about(request):
    return render(request, 'educational/about.html')


def contact(request):
    return render(request, 'educational/contact.html')


def submit_form(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        message = request.POST.get('message')

        ContactMessage.objects.create(
            name=name,
            email=email,
            phone=phone,
            message=message
        )

        messages.success(request, 'Your message has been sent successfully!')
        return redirect('contact')

    return redirect('contact')


def search_all(request):
    query = request.GET.get('q', '').strip().lower()
    results = []

    if not query:
        return JsonResponse({'results': results})

    # Search in Heading
    headings = Heading.objects.filter(title__icontains=query)
    for heading in headings:
        title_classes = TitleClass.objects.filter(title=heading)
        for title_class in title_classes:
            results.append({
                'display': f"{heading.title} > {title_class.class_name.name}",
                'url': f"/class/{title_class.class_name.id}/heading/{heading.id}/subjects/"
            })

    if results:
        return JsonResponse({'results': results})

    # Search in ClassName
    classes = ClassName.objects.filter(name__icontains=query)
    for class_obj in classes:
        title_classes = TitleClass.objects.filter(class_name=class_obj)
        for title_class in title_classes:
            results.append({
                'display': f"{title_class.title.title} > {class_obj.name}",
                'url': f"/class/{class_obj.id}/heading/{title_class.title.id}/subjects/"
            })

    if results:
        return JsonResponse({'results': results})

    # Search in Subject
    subjects = Subject.objects.filter(name__icontains=query)
    for subject in subjects:
        subject_links = TitleClassSubject.objects.filter(subject=subject)
        for link in subject_links:
            heading = link.title_class.title
            class_name = link.title_class.class_name
            results.append({
                'display': f"{heading.title} > {class_name.name} > {subject.name}",
                'url': f"/class/{class_name.id}/subject/{subject.id}/"
            })

    if results:
        return JsonResponse({'results': results})

    # Search in Chapter
    chapters = Chapter.objects.filter(name__icontains=query)
    for chapter in chapters:
        sub_chapters = TitleClassSubChapter.objects.filter(chapter=chapter)
        for sub in sub_chapters:
            heading = sub.title_class_subject.title_class.title
            class_name = sub.title_class_subject.title_class.class_name
            subject = sub.title_class_subject.subject
            results.append({
                'display': f"{heading.title} > {class_name.name} > {subject.name} > {chapter.name}",
                'url': f"/class/{class_name.id}/subject/{subject.id}/"
            })

    return JsonResponse({'results': results})

def subjects(request, class_id, heading_id):
    class_obj = get_object_or_404(ClassName, id=class_id)
    heading = get_object_or_404(Heading, id=heading_id)
    title_class = get_object_or_404(TitleClass, title=heading, class_name=class_obj)

    subjects = TitleClassSubject.objects.filter(title_class=title_class)

    context = {
        'class_obj': class_obj,
        'heading': heading,
        'subjects': subjects
    }
    return render(request, 'educational/subjects.html', context)


def subject_detail(request, class_id, subject_id):
    class_obj = get_object_or_404(ClassName, id=class_id)
    subject = get_object_or_404(Subject, id=subject_id)

    title_class = get_object_or_404(TitleClass, class_name=class_obj)
    title_class_subject = get_object_or_404(TitleClassSubject, title_class=title_class, subject=subject)
    chapters = TitleClassSubChapter.objects.filter(title_class_subject=title_class_subject)

    context = {
        'subject': subject,
        'class_subject_chapters': chapters
    }
    return render(request, 'educational/subject_detail.html', context)


def get_chapter_categories(request, chapter_id):
    try:
        chapter = Chapter.objects.get(id=chapter_id)
        tcsc_list = TitleClassSubChapterCategory.objects.filter(
            title_class_sub_chapter__chapter=chapter
        )

        categories_data = []
        for item in tcsc_list:
            category = item.content_category
            categories_data.append({
                'id': category.id,
                'name': category.name
            })

        return JsonResponse({'categories': categories_data})
    except Chapter.DoesNotExist:
        return JsonResponse({'error': 'Chapter not found'}, status=404)


def get_category_content(request, chapter_id, category_id):
    try:
        link = TitleClassSubChapterCategory.objects.get(
            title_class_sub_chapter__chapter_id=chapter_id,
            content_category_id=category_id
        )
    except TitleClassSubChapterCategory.DoesNotExist:
        return JsonResponse({'error': 'No content found'}, status=404)

    content_data = []

    # MCQs
    for item in MCQ.objects.filter(title_class_sub_chapter_category=link):
        content_data.append({
            'type': 'mcq',
            'question': item.question,
            'option1': item.option1,
            'option2': item.option2,
            'option3': item.option3,
            'option4': item.option4,
            'correct_option': item.correct_option
        })

    # Short Answers
    for item in ShortAnswer.objects.filter(title_class_sub_chapter_category=link):
        content_data.append({
            'type': 'short_answer',
            'question': item.question,
            'answer': item.answer
        })

    # Detailed Answers
    for item in DetailedAnswer.objects.filter(title_class_sub_chapter_category=link):
        content_data.append({
            'type': 'detailed_answer',
            'question': item.question,
            'detailed_answer': item.detailed_answer
        })

    # True/False
    for item in TrueOrFalse.objects.filter(title_class_sub_chapter_category=link):
        content_data.append({
            'type': 'true_or_false',
            'question': item.question,
            'is_true': item.is_true
        })

    # Fill in the blanks
    for item in FillInTheBlanks.objects.filter(title_class_sub_chapter_category=link):
        content_data.append({
            'type': 'fill_in_the_blanks',
            'question': item.question,
            'answer': item.answer
        })

    # Notes
    for item in Notes.objects.filter(title_class_sub_chapter_category=link):
        content_data.append({
            'type': 'notes',
            'title': item.title,
            'file_url': item.file.url if item.file else ''
        })

    # Chapter Content
    for item in ChapterContent.objects.filter(title_class_sub_chapter_category=link):
        content_data.append({
            'type': 'chapter_content',
            'title': item.title,
            'file_url': item.file.url if item.file else ''
        })

    return JsonResponse({'content': content_data})
