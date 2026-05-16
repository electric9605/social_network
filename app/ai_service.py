from textblob import TextBlob
import re

class AIService:
    @staticmethod
    def analyze_sentiment(text: str) -> str:
        text_lower = text.lower()
        
        negative_words = ['kill', 'murder', 'death', 'blood', 'war', 'attack', 'fight', 'violence', 'hate', 'bad', 'evil', 
                        'убийство', 'смерть', 'кровь', 'война', 'атака', 'ненависть', 'плохой', 'жестоко', 'ужасно']
        
        positive_words = ['good', 'great', 'awesome', 'nice', 'love', 'happy', 'beautiful', 'wonderful', 'excellent',
                        'хорошо', 'отлично', 'классно', 'люблю', 'счастье', 'красиво', 'замечательно', 'прекрасно']
        
        for word in negative_words:
            if word in text_lower:
                return "negative"
        
        for word in positive_words:
            if word in text_lower:
                return "positive"
        
        try:
            blob = TextBlob(text)
            polarity = blob.sentiment.polarity
            
            if polarity > 0.1:
                return "positive"
            elif polarity < -0.1:
                return "negative"
            else:
                return "neutral"
        except:
            return "neutral"
    
    @staticmethod
    def detect_age_rating(text: str) -> int:
        text_lower = text.lower()
        
        sexual_words = ['sex', 'porn', 'erotic', 'naked', 'strip', 'xxx']
        violence_words = ['kill', 'murder', 'death', 'blood', 'war', 'attack', 'fight', 'violence']
        
        for word in sexual_words:
            if word in text_lower:
                return 18
        
        for word in violence_words:
            if word in text_lower:
                return 16
        
        if len(text) > 500:
            return 12
        
        return 0
    
    @staticmethod
    def analyze_post(content: str, title: str) -> dict:
        full_text = f"{title}. {content}"
        return {
            "sentiment": AIService.analyze_sentiment(full_text),
            "age_rating": AIService.detect_age_rating(full_text)
        }